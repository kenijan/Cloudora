import hashlib
import hmac
import secrets
from datetime import timedelta
from functools import wraps

from flask import current_app, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from cloudora.api import api_blueprint
from cloudora.extensions import db
from cloudora.models import TelegramIdentity, TelegramLoginChallenge, User
from cloudora.models.telegram_login_challenge import utcnow


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="cloudora-auth-v1")


def _response_error(code, message, status):
    return jsonify({"success": False, "error": {"code": code, "message": message}}), status


def authenticated_user():
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    try:
        payload = _serializer().loads(token, max_age=current_app.config["AUTH_TOKEN_MAX_AGE_SECONDS"])
    except (BadSignature, SignatureExpired):
        return None
    user_id = payload.get("sub") if isinstance(payload, dict) else None
    if not user_id:
        return None
    user = db.session.get(User, user_id)
    if user is None or user.status != "active":
        return None
    return user


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = authenticated_user()
        if user is None:
            return _response_error("UNAUTHORIZED", "A valid bearer token is required.", 401)
        return view(user, *args, **kwargs)
    return wrapped


@api_blueprint.post("/auth/telegram/challenge")
def create_telegram_challenge():
    bot_username = current_app.config.get("TELEGRAM_BOT_USERNAME", "").strip().lstrip("@")
    if not bot_username:
        return _response_error("TELEGRAM_NOT_CONFIGURED", "Telegram bot username is not configured.", 503)

    challenge_id = secrets.token_urlsafe(32)
    poll_secret = secrets.token_urlsafe(32)
    expires_at = utcnow() + timedelta(seconds=current_app.config["TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS"])
    challenge = TelegramLoginChallenge(
        id=challenge_id,
        poll_secret_hash=hashlib.sha256(poll_secret.encode("utf-8")).hexdigest(),
        expires_at=expires_at
    )
    db.session.add(challenge)
    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "challenge_id": challenge_id,
            "poll_secret": poll_secret,
            "status": "pending",
            "expires_at": expires_at.isoformat() + "Z",
            "deep_link": f"https://t.me/{bot_username}?start={challenge_id}"
        }
    }), 201


@api_blueprint.get("/auth/telegram/challenge/<challenge_id>")
def get_telegram_challenge(challenge_id):
    challenge = db.session.get(TelegramLoginChallenge, challenge_id)
    if challenge is None:
        return _response_error("CHALLENGE_NOT_FOUND", "Login challenge was not found.", 404)

    supplied_poll_secret = request.headers.get("X-Cloudora-Poll-Secret", "")
    supplied_hash = hashlib.sha256(supplied_poll_secret.encode("utf-8")).hexdigest()
    if not supplied_poll_secret or not hmac.compare_digest(challenge.poll_secret_hash, supplied_hash):
        return _response_error("INVALID_POLL_SECRET", "Challenge polling authorization failed.", 401)

    if challenge.status == "pending" and challenge.expires_at <= utcnow():
        challenge.status = "expired"
        db.session.commit()

    data = {"challenge_id": challenge.id, "status": challenge.status}
    if challenge.status == "completed" and challenge.user_id:
        data["access_token"] = _serializer().dumps({"sub": challenge.user_id})
        data["token_type"] = "Bearer"
        data["expires_in"] = current_app.config["AUTH_TOKEN_MAX_AGE_SECONDS"]
    return jsonify({"success": True, "data": data}), 200


@api_blueprint.post("/auth/telegram/webhook")
def telegram_webhook():
    expected_secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET", "")
    supplied_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected_secret or not hmac.compare_digest(expected_secret, supplied_secret):
        return _response_error("INVALID_WEBHOOK_SECRET", "Webhook verification failed.", 401)

    update = request.get_json(silent=True) or {}
    if update.get("channel_post"):
        from cloudora.api.channels import process_channel_post
        connected = process_channel_post(update)
        return jsonify({"success": True, "data": {"accepted": True, "channel_connected": connected}}), 200

    message = update.get("message") or {}
    chat = message.get("chat") or {}
    sender = message.get("from") or {}
    message_text = message.get("text") or ""

    if chat.get("type") != "private" or not sender.get("id"):
        return jsonify({"success": True, "data": {"accepted": True}}), 200

    parts = message_text.strip().split()
    if len(parts) != 2 or parts[0].split("@", 1)[0] != "/start":
        return jsonify({"success": True, "data": {"accepted": True}}), 200

    challenge = db.session.get(TelegramLoginChallenge, parts[1])
    if challenge is None or challenge.status != "pending" or challenge.expires_at <= utcnow():
        return jsonify({"success": True, "data": {"accepted": True}}), 200

    telegram_user_id = str(sender["id"])
    identity = db.session.execute(
        db.select(TelegramIdentity).where(TelegramIdentity.telegram_user_id == telegram_user_id)
    ).scalar_one_or_none()

    if identity is None:
        user = User(status="active")
        db.session.add(user)
        db.session.flush()
        identity = TelegramIdentity(
            user_id=user.id,
            telegram_user_id=telegram_user_id,
            username=sender.get("username"),
            verified_at=utcnow()
        )
        db.session.add(identity)
    else:
        user = db.session.get(User, identity.user_id)
        identity.username = sender.get("username")
        identity.verified_at = utcnow()
        if user is None:
            return _response_error("ACCOUNT_INCONSISTENT", "Telegram identity has no account.", 409)
        user.status = "active"

    challenge.status = "completed"
    challenge.user_id = user.id
    challenge.completed_at = utcnow()
    db.session.commit()
    return jsonify({"success": True, "data": {"accepted": True, "status": "completed"}}), 200


@api_blueprint.get("/auth/me")
@require_auth
def get_current_user(user):
    identity = db.session.execute(
        db.select(TelegramIdentity).where(TelegramIdentity.user_id == user.id)
    ).scalar_one_or_none()
    return jsonify({
        "success": True,
        "data": {
            "id": user.id,
            "status": user.status,
            "telegram": {
                "user_id": identity.telegram_user_id,
                "username": identity.username
            } if identity else None
        }
    }), 200
