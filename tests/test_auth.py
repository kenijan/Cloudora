def test_telegram_login_completes_challenge_and_returns_session(client):
    challenge_response = client.post("/api/v1/auth/telegram/challenge")
    assert challenge_response.status_code == 201
    challenge = challenge_response.get_json()["data"]
    challenge_id = challenge["challenge_id"]
    poll_secret = challenge["poll_secret"]
    assert challenge["deep_link"].startswith("https://t.me/cloudora_test_bot?start=")

    webhook_response = client.post(
        "/api/v1/auth/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"},
        json={
            "update_id": 1001,
            "message": {
                "chat": {"id": 123456, "type": "private"},
                "from": {"id": 123456, "username": "cloudora_user"},
                "text": f"/start {challenge_id}"
            }
        }
    )
    assert webhook_response.status_code == 200

    poll_response = client.get(
        f"/api/v1/auth/telegram/challenge/{challenge_id}",
        headers={"X-Cloudora-Poll-Secret": poll_secret}
    )
    assert poll_response.status_code == 200
    poll_data = poll_response.get_json()["data"]
    assert poll_data["status"] == "completed"
    assert poll_data["token_type"] == "Bearer"

    account_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {poll_data['access_token']}"}
    )
    assert account_response.status_code == 200
    account = account_response.get_json()["data"]
    assert account["telegram"]["user_id"] == "123456"
    assert account["telegram"]["username"] == "cloudora_user"


def test_challenge_polling_requires_private_poll_secret(client):
    challenge_response = client.post("/api/v1/auth/telegram/challenge")
    challenge_id = challenge_response.get_json()["data"]["challenge_id"]

    response = client.get(f"/api/v1/auth/telegram/challenge/{challenge_id}")

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "INVALID_POLL_SECRET"


def test_telegram_webhook_rejects_invalid_secret(client):
    response = client.post("/api/v1/auth/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"}, json={})

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "INVALID_WEBHOOK_SECRET"


def test_auth_me_rejects_missing_bearer_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_telegram_login_ignores_group_chat_start_messages(client):
    challenge_response = client.post("/api/v1/auth/telegram/challenge")
    challenge = challenge_response.get_json()["data"]
    challenge_id = challenge["challenge_id"]

    client.post(
        "/api/v1/auth/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"},
        json={
            "message": {
                "chat": {"id": -123, "type": "group"},
                "from": {"id": 123456},
                "text": f"/start {challenge_id}"
            }
        }
    )

    poll_response = client.get(
        f"/api/v1/auth/telegram/challenge/{challenge_id}",
        headers={"X-Cloudora-Poll-Secret": challenge["poll_secret"]}
    )
    assert poll_response.get_json()["data"]["status"] == "pending"
