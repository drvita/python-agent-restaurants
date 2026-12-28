# `webhook` — Sakura Bistro Omnichannel Agent Harness Service

Primary FastAPI service implementing the Hexagonal Architecture documented in [ARCHITECTURE.md](ARCHITECTURE.md).

## Local Development

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

alembic upgrade head
python -m src.adapters.outbound.persistence.seed
uvicorn src.config.main:app --reload --port 8000
```

## Useful Commands

```bash
# Architectural boundary checks
lint-imports

# Linting
ruff check src tests

# Unit and integration tests (offline, mocked LLM)
pytest

# Verify reversible Alembic migrations
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

## HTTP Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service, database connectivity, and harness status |
| `GET` | `/` | Mobile-first Web Chat demo (no customer login) |
| `GET` | `/admin` | Demo knowledge base panel (PDFs and text notes) |
| `POST` | `/api/v1/chat` | Direct web chat API (`{ thread_id, message }`) |
| `GET` | `/api/webhooks/whatsapp` | Meta Cloud API `hub.challenge` verification |
| `POST` | `/api/webhooks/whatsapp` | Meta Cloud API webhook (HMAC `X-Hub-Signature-256`) |
| `POST` | `/api/webhooks/telegram` | Telegram Bot API webhook |
| `POST` | `/api/v1/admin/login` | Demo admin authentication |
| `GET/POST/PUT/DELETE` | `/api/v1/admin/knowledge` | Protected CRUD for PDFs and text notes |
