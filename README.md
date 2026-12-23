# Cloudora

**Your Files. Your Cloud. Your Control.**

Cloudora is an open-source, cross-platform personal cloud-storage platform that uses each user's private Telegram channel as the underlying storage layer.

## Project status

- Milestone 01: Flask foundation, database models, configuration, health endpoint, and test scaffold.
- Milestone 02: Telegram bot deep-link authentication, one-time login challenges, webhook verification, signed bearer session tokens, and authentication tests.
- Milestone 03: Authenticated private-channel connection challenges, bot administrator permission verification, channel connection status, and disconnect API.

File uploads, downloads, channel indexing, and storage management are not implemented yet.

## Architecture

- Backend: Python, Flask application factory, Flask-SQLAlchemy, Flask-Migrate
- Database: SQLite by default; PostgreSQL through `DATABASE_URL`
- API: REST under `/api/v1`
- Authentication: Telegram bot deep link + secret-protected webhook; signed bearer session tokens
- Storage connection: private channel challenge, one-time channel post, Telegram `getChatMember` permission verification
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
- `TELEGRAM_BOT_TOKEN`: bot token; server-side only, never put it in a client app
- `TELEGRAM_WEBHOOK_SECRET`: random secret used to verify Telegram webhook requests
- `AUTH_TOKEN_MAX_AGE_SECONDS`: bearer session lifetime
- `TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS`: login challenge lifetime
- `TELEGRAM_CHANNEL_CHALLENGE_TTL_SECONDS`: channel connection challenge lifetime

Never commit `.env` or real secrets.

## Initialize the database

```bash
flask --app run.py db init
flask --app run.py db migrate -m "initial schema"
flask --app run.py db upgrade
```

For an existing database, generate and apply a new migration after updating the models:

```bash
flask --app run.py db migrate -m "add Telegram channel connection challenges and unique channel ownership"
flask --app run.py db upgrade
```

Review generated migrations before applying them to production databases.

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

## Telegram private-channel connection

1. Authenticate and request `POST /api/v1/storage/telegram/channel/challenge`.
2. Store the returned `poll_secret` securely. The API returns a one-time `verification_code`.
3. Add the configured Cloudora bot to the private channel as an administrator and grant permission to post messages.
4. Publish the exact verification code as a new channel post. Do not share the code publicly.
5. Telegram sends a `channel_post` update to the webhook. Cloudora checks the webhook secret, calls Telegram `getMe` and `getChatMember`, and confirms that the bot is an administrator with `can_post_messages` enabled (or is the channel creator).
6. Poll `GET /api/v1/storage/telegram/channel/challenge/<challenge_id>` using both the bearer token and `X-Cloudora-Poll-Secret` header.
7. Read the active connection through `GET /api/v1/storage/telegram/channel`. Disconnect using `DELETE /api/v1/storage/telegram/channel`.

The webhook must be configured to deliver `message` and `channel_post` updates. For a deployed service, use HTTPS. The bot token remains on the backend only. A channel can be linked to only one Cloudora account.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/telegram/challenge` | Create login challenge |
| GET | `/api/v1/auth/telegram/challenge/<id>` | Poll login challenge |
| POST | `/api/v1/auth/telegram/webhook` | Receive Telegram updates |
| GET | `/api/v1/auth/me` | Read authenticated account |
| POST | `/api/v1/storage/telegram/channel/challenge` | Create channel connection challenge |
| GET | `/api/v1/storage/telegram/channel/challenge/<id>` | Poll channel connection challenge |
| GET | `/api/v1/storage/telegram/channel` | Read connected channel |
| DELETE | `/api/v1/storage/telegram/channel` | Disconnect channel |
| GET | `/api/v1/health` | Service health |

## Test

```bash
pytest
```

## Security status

This is an early development foundation. It does not yet implement refresh tokens, logout/revocation, rate limiting, bot webhook registration, channel sync, tenant-scoped file authorization, or production monitoring. Do not expose it as a production service until those controls are implemented and reviewed.

## License

MIT. See `LICENSE`.
