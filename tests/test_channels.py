from datetime import timedelta
import hashlib
import secrets

from itsdangerous import URLSafeTimedSerializer


def create_access_token(app, user_id):
    with app.app_context():
        serializer = URLSafeTimedSerializer(app.config["SECRET_KEY"], salt="cloudora-auth-v1")
        return serializer.dumps({"sub": user_id})


def create_active_user(app):
    from cloudora.extensions import db
    from cloudora.models import User

    with app.app_context():
        user = User(status="active")
        db.session.add(user)
        db.session.commit()
        return user.id


def test_channel_connection_challenge_requires_authentication(client):
    response = client.post("/api/v1/storage/telegram/channel/challenge")

    assert response.status_code == 401


def test_channel_connection_challenge_and_polling(app, client, monkeypatch):
    from cloudora.api import channels
    from cloudora.extensions import db
    from cloudora.models import StorageConnection, TelegramChannelChallenge

    user_id = create_active_user(app)
    token = create_access_token(app, user_id)
    headers = {"Authorization": f"Bearer {token}"}

    challenge_response = client.post("/api/v1/storage/telegram/channel/challenge", headers=headers)
    assert challenge_response.status_code == 201
    payload = challenge_response.get_json()["data"]
    challenge_id = payload["challenge_id"]
    poll_secret = payload["poll_secret"]
    code = payload["verification_code"]

    monkeypatch.setattr(channels, "_bot_can_store_in_channel", lambda _channel_id: True)
    with app.app_context():
        assert channels.process_channel_post({"channel_post": {"chat": {"id": -100123, "type": "channel", "title": "Private Vault"}, "text": code}}) is True

    poll_response = client.get(
        f"/api/v1/storage/telegram/channel/challenge/{challenge_id}",
        headers={**headers, "X-Cloudora-Poll-Secret": poll_secret}
    )
    assert poll_response.status_code == 200
    poll_data = poll_response.get_json()["data"]
    assert poll_data["status"] == "completed"
    assert poll_data["channel"]["id"] == "-100123"

    connection_response = client.get("/api/v1/storage/telegram/channel", headers=headers)
    assert connection_response.get_json()["data"]["connected"] is True

    with app.app_context():
        connection = db.session.execute(db.select(StorageConnection)).scalar_one()
        assert connection.telegram_channel_id == "-100123"
        challenge = db.session.get(TelegramChannelChallenge, challenge_id)
        assert challenge.status == "completed"


def test_channel_post_with_wrong_code_does_not_connect(app, monkeypatch):
    from cloudora.api import channels
    from cloudora.extensions import db
    from cloudora.models import TelegramChannelChallenge, User
    from cloudora.models.telegram_channel_challenge import utcnow

    with app.app_context():
        user = User(status="active")
        db.session.add(user)
        db.session.flush()
        code = "CLOUDORA-expected-code"
        challenge = TelegramChannelChallenge(
            id=secrets.token_urlsafe(20),
            user_id=user.id,
            code_hash=hashlib.sha256(code.encode()).hexdigest(),
            poll_secret_hash=hashlib.sha256(b"poll-secret").hexdigest(),
            expires_at=utcnow() + timedelta(minutes=5)
        )
        db.session.add(challenge)
        db.session.commit()
        monkeypatch.setattr(channels, "_bot_can_store_in_channel", lambda _channel_id: True)
        assert channels.process_channel_post({"channel_post": {"chat": {"id": -100999, "type": "channel"}, "text": "not-the-code"}}) is False
        assert challenge.status == "pending"


def test_channel_webhook_requires_telegram_secret(client):
    response = client.post(
        "/api/v1/auth/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
        json={"channel_post": {"chat": {"id": -1001, "type": "channel"}, "text": "CLOUDORA-invalid"}}
    )

    assert response.status_code == 401
