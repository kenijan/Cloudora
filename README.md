# Cloudora

**Your Files. Your Cloud. Your Control.**

Cloudora is an open-source, cross-platform personal cloud-storage platform that uses each user's private Telegram channel as the underlying storage layer.

## Project status

- Milestone 01: Flask foundation, database models, configuration, health endpoint, and test scaffold.
- Milestone 02: Telegram bot deep-link authentication, one-time login challenges, webhook verification, signed bearer session tokens, and authentication tests.

Storage, Telegram channel linking, and file transfer are not implemented yet.

## Architecture

- Backend: Python, Flask application factory, Flask-SQLAlchemy, Flask-Migrate
- Database: SQLite by default; PostgreSQL through `DATABASE_URL`
- API: REST under `/api/v1`
- Authentication: Telegram bot deep link + secret-protected webhook; signed bearer session tokens
- Tests: pytest
- Future clients: React + TypeScript web, Tauri desktop, React Native mobile

## Requirements

- Python 3.11 or newer
- pip
- A Telegram bot created through BotFather
- A public HTTPS endpoint for the Telegram webhook in deployed environments
- Optional: PostgreSQL for hosted deployments

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

On Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set these values in `.env`:

- `SECRET_KEY`: long, random application signing key
- `TELEGRAM_BOT_USERNAME`: bot username without the `@`
- `TELEGRAM_WEBHOOK_SECRET`: random secret used to verify Telegram webhook requests
- `AUTH_TOKEN_MAX_AGE_SECONDS`: bearer session lifetime
- `TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS`: login challenge lifetime

Never commit `.env` or real secrets.

## Initialize the database

```bash
flask --app run.py db init
flask --app run.py db migrate -m "initial schema"
flask --app run.py db upgrade
```

For an existing database, generate and apply a new migration after updating the models:

```bash
flask --app run.py db migrate -m "add telegram login challenges"
flask --app run.py db upgrade
```

## Run

```bash
flask --app run.py run --debug
```

## Telegram login flow

1. The client requests `POST /api/v1/auth/telegram/challenge`.
2. The API returns a challenge ID, a separate private polling secret, and a `https://t.me/<bot>?start=<challenge>` deep link.
3. The client stores the polling secret securely and opens the Telegram deep link. The user starts the bot in a private chat.
4. Configure the bot webhook to `POST /api/v1/auth/telegram/webhook` and set Telegram's webhook secret token to the same value as `TELEGRAM_WEBHOOK_SECRET`.
5. The webhook verifies the secret header, validates the private-chat update, and completes the challenge for the Telegram account.
6. The client polls `GET /api/v1/auth/telegram/challenge/<challenge_id>` with the `X-Cloudora-Poll-Secret` header. When complete, the API returns a signed bearer token.
7. The client sends `Authorization: Bearer <token>` to `GET /api/v1/auth/me`.

The polling secret is separate from the deep-link challenge ID so that possession of a forwarded Telegram link alone does not grant access to the resulting session. The webhook URL must be publicly reachable over HTTPS for Telegram to deliver updates. Do not expose the webhook secret, polling secret, or bot token in public client logs.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/telegram/challenge` | Create login challenge |
| GET | `/api/v1/auth/telegram/challenge/<id>` | Poll challenge status and receive session token |
| POST | `/api/v1/auth/telegram/webhook` | Receive Telegram bot updates |
| GET | `/api/v1/auth/me` | Read authenticated account |
| GET | `/api/v1/health` | Service health |

## Test

```bash
pytest
```

## Security status

This is an early development foundation. It does not yet implement refresh tokens, logout/revocation, rate limiting, bot webhook registration, tenant-scoped storage authorization, or production monitoring. Do not expose it as a production service until those controls are implemented and reviewed.

## License

MIT. See `LICENSE`.
