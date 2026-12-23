import hashlib
import hmac
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from flask import current_app, jsonify, request
from sqlalchemy.exc import IntegrityError

from cloudora.api import api_blueprint
from cloudora.api.auth import _response_error, require_auth
from cloudora.extensions import db
from cloudora.models import StorageConnection, TelegramChannelChallenge
from cloudora.models.telegram_channel_challenge import utcnow


def _telegram_api(method, payload):
    token = current_app.config.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return None
    url = f"https://api.telegram.org/bot{token}/{method}"
    body = urllib.parse.urlencode(payload).encode("utf-8")
    request_object = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(request_object, timeout=8) as response:
            result = json.loads(response.read().decode("utf-8"))
        if result.get("ok"):
            return result.get("result")
    except (urllib.error.URLError, TimeoutError, ValueError):
        current_app.logger.warning("Telegram API request failed: %s", method)
    return None


def _bot_can_store_in_channel(channel_id):
    bot = _telegram_api("getMe", {})
    if not bot or not bot.get("id"):
        return False
    member = _telegram_api("getChatMember", {"chat_id": channel_id, "user_id": bot["id"]})
    if not member:
        return False
    status = member.get("status")
    if status == "creator":
        return True
    return status == "administrator" and member.get("can_post_messages") is True


@api_blueprint.post("/storage/telegram/channel/challenge")
@require_auth
def create_channel_challenge(user):
    bot_username = current_app.config.get("TELEGRAM_BOT_USERNAME", "")
    if not bot_username or not current_app.config.get("TELEGRAM_BOT_TOKEN"):
        return _response_error("TELEGRAM_NOT_CONFIGURED", "Telegram bot credentials are not configured on the server.", 503)

    challenge_id = secrets.token_urlsafe(32)
    verification_code = f"CLOUDORA-{secrets.token_urlsafe(12)}"
    poll_secret = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(seconds=current_app.config["TELEGRAM_CHANNEL_CHALLENGE_TTL_SECONDS"])
    challenge = TelegramChannelChallenge(
        id=challenge_id,
        user_id=user.id,
        code_hash=hashlib.sha256(verification_code.encode("utf-8")).hexdigest(),
        poll_secret_hash=hashlib.sha256(poll_secret.encode("utf-8")).hexdigest(),
        expires_at=expires_at
    )
    db.session.add(challenge)
    db.session.commit()
    return jsonify({
        "success": True,
        "data": {
            "challenge_id": challenge_id,
            "verification_code": verification_code,
            "poll_secret": poll_secret,
            "status": "pending",
            "expires_at": expires_at.isoformat() + "Z",
            "instructions": [
                f"Add @{bot_username} to your private Telegram channel as an administrator.",
                "Grant the bot permission to post messages.",
                "Publish the exact verification_code as a new channel post.",
                "Keep the poll_secret private and poll the challenge endpoint until it completes."
            ]
        }
    }), 201


@api_blueprint.get("/storage/telegram/channel/challenge/<challenge_id>")
@require_auth
def get_channel_challenge(user, challenge_id):
    challenge = db.session.get(TelegramChannelChallenge, challenge_id)
    if challenge is None or challenge.user_id != user.id:
        return _response_error("CHALLENGE_NOT_FOUND", "Channel connection challenge was not found.", 404)

    supplied_secret = request.headers.get("X-Cloudora-Poll-Secret", "")
    supplied_hash = hashlib.sha256(supplied_secret.encode("utf-8")).hexdigest()
    if not supplied_secret or not hmac.compare_digest(challenge.poll_secret_hash, supplied_hash):
        return _response_error("INVALID_POLL_SECRET", "Challenge polling authorization failed.", 401)

    if challenge.status == "pending" and challenge.expires_at <= utcnow():
        challenge.status = "expired"
        db.session.commit()

    data = {"challenge_id": challenge.id, "status": challenge.status}
    if challenge.status == "completed":
        data["channel"] = {"id": challenge.telegram_channel_id, "title": challenge.channel_title}
    return jsonify({"success": True, "data": data}), 200


@api_blueprint.get("/storage/telegram/channel")
@require_auth
def get_channel_connection(user):
    connection = db.session.execute(
        db.select(StorageConnection).where(StorageConnection.user_id == user.id)
    ).scalar_one_or_none()
    if connection is None:
        return jsonify({"success": True, "data": {"connected": False, "channel": None}}), 200
    return jsonify({
        "success": True,
        "data": {
            "connected": connection.status == "connected",
            "channel": {
                "id": connection.telegram_channel_id,
                "title": connection.channel_title,
                "bot_is_admin": connection.bot_is_admin,
                "status": connection.status,
                "verified_at": connection.verified_at.isoformat() if connection.verified_at else None
            }
        }
    }), 200


@api_blueprint.delete("/storage/telegram/channel")
@require_auth
def disconnect_channel(user):
    connection = db.session.execute(
        db.select(StorageConnection).where(StorageConnection.user_id == user.id)
    ).scalar_one_or_none()
    if connection is None:
        return jsonify({"success": True, "data": {"disconnected": True}}), 200
    db.session.delete(connection)
    db.session.commit()
    return jsonify({"success": True, "data": {"disconnected": True}}), 200


def process_channel_post(update):
    message = update.get("channel_post") or {}
    chat = message.get("chat") or {}
    message_text = (message.get("text") or "").strip()
    if chat.get("type") != "channel" or not message_text:
        return False

    code_hash = hashlib.sha256(message_text.encode("utf-8")).hexdigest()
    challenge = db.session.execute(
        db.select(TelegramChannelChallenge).where(
            TelegramChannelChallenge.code_hash == code_hash,
            TelegramChannelChallenge.status == "pending"
        )
    ).scalar_one_or_none()
    if challenge is None:
        return False

    if challenge.expires_at <= utcnow():
        challenge.status = "expired"
        db.session.commit()
        return False

    channel_id = str(chat.get("id", ""))
    if not channel_id or not _bot_can_store_in_channel(channel_id):
        return False

    existing_channel = db.session.execute(
        db.select(StorageConnection).where(StorageConnection.telegram_channel_id == channel_id)
    ).scalar_one_or_none()
    if existing_channel is not None and existing_channel.user_id != challenge.user_id:
        challenge.status = "rejected"
        db.session.commit()
        return False

    connection = db.session.execute(
        db.select(StorageConnection).where(StorageConnection.user_id == challenge.user_id)
    ).scalar_one_or_none()
    if connection is None:
        connection = StorageConnection(user_id=challenge.user_id)
        db.session.add(connection)

    from datetime import datetime, timezone
    connection.telegram_channel_id = channel_id
    connection.channel_title = chat.get("title")
    connection.bot_is_admin = True
    connection.status = "connected"
    connection.verified_at = datetime.now(timezone.utc)
    challenge.telegram_channel_id = channel_id
    challenge.channel_title = chat.get("title")
    challenge.status = "completed"
    challenge.completed_at = utcnow()
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        current_app.logger.warning("Telegram channel connection uniqueness conflict")
        return False
    return True
