# Cloudora

**Your Files. Your Cloud. Your Control.**

Cloudora is an open-source, cross-platform personal cloud-storage platform that uses each user's private Telegram channel as the underlying storage layer.

## Project status

Milestone 01 — foundation scaffold. This repository currently contains the Flask application foundation, database models, versioned health API, configuration, migrations setup, and automated tests. Telegram integration and user-facing storage features are not implemented yet.

## Architecture

- Backend: Python, Flask application factory, Flask-SQLAlchemy, Flask-Migrate
- Database: SQLite by default; PostgreSQL through `DATABASE_URL`
- API: REST under `/api/v1`
- Tests: pytest
- Future clients: React + TypeScript web, Tauri desktop, React Native mobile

## Requirements

- Python 3.11 or newer
- pip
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

## Initialize the database

```bash
flask --app run.py db init
flask --app run.py db migrate -m "initial schema"
flask --app run.py db upgrade
```

For a clean development database, the first migration can be generated with the commands above. Commit generated migration files.

## Run

```bash
flask --app run.py run --debug
```

The API health endpoint is:

`GET http://127.0.0.1:5000/api/v1/health`

## Test

```bash
pytest
```

## Configuration

See `.env.example`. Never commit real credentials, Telegram bot tokens, signing keys, or encryption keys.

## Security status

This foundation does not yet implement authentication, tenant authorization, Telegram channel ownership checks, or file transfer. Do not expose it as a production service until those controls are implemented and tested.

## License

MIT. See `LICENSE`.
