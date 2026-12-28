# Sakura Bistro — Omnichannel AI Agent Harness

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-0F766E.svg)](LICENSE.md)

An open-source, portfolio-ready **omnichannel AI agent middleware** built with **Hexagonal Architecture (*Ports & Adapters*)**, **FastAPI**, **LangGraph**, and **SQLAlchemy 2.0**.

## Why It Matters

Businesses rarely want to rebuild and maintain separate AI bots for every customer channel. Sakura Bistro proves how a **single, framework-agnostic conversation core** handles customer inquiries, semantic menu discovery, cart management, and order placement across **WhatsApp Cloud API (Meta)**, **Telegram Bot API**, and a **mobile-first Web Chat (`/`)**—while isolating administrative knowledge management (PDF uploads and text notes) inside a dedicated **`/admin`** panel.

## Key Features

- **Hexagonal Architecture:** Pure `src/domain/` layer with zero external framework imports, enforced automatically by `import-linter`.
- **Omnichannel by Design:** WhatsApp Cloud API (with `hub.challenge` and HMAC `X-Hub-Signature-256` verification), Telegram Bot API (with secret token validation), and public Web Chat (`POST /api/v1/chat`).
- **Extensible Agent Harness:** Native customer-only tool registry (`search_knowledge`, `search_menu`, `get_menu_item`, `get_cart`, `add_to_cart`, `remove_from_cart`, `clear_cart`, `place_order`) plus optional external **MCP** tool loading via `MCP_SERVERS_JSON`.
- **Multi-Engine Persistence:** Switch cleanly between **SQLite** (zero-setup default), **PostgreSQL**, and **MySQL** via `DATABASE_TYPE` and `DATABASE_URL`. Versioned, reversible migrations via **Alembic**.
- **Built-in Demo UI (no Node build step):**
  - `/` — Mobile-first landing page and WhatsApp-style chat emulator.
  - `/admin` — Knowledge base panel to upload multiple PDFs and manage text notes with copyable demo credentials in development mode.

## Architecture

- Monorepo architecture overview: [ARCHITECTURE.md](ARCHITECTURE.md)
- Service-level Hexagonal contract: [webhook/ARCHITECTURE.md](webhook/ARCHITECTURE.md)
- Change history: [CHANGELOG.md](CHANGELOG.md)

## Quickstart (60 seconds with `venv` + SQLite)

```bash
cd webhook
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Run migrations and seed the demo menu (idempotent)
alembic upgrade head
python -m src.adapters.outbound.persistence.seed

# Start the server
uvicorn src.config.main:app --reload --port 8000
```

Open:
- **Web Chat Demo:** `http://localhost:8000/`
- **Admin Knowledge Panel:** `http://localhost:8000/admin`
- **Health Check:** `http://localhost:8000/api/health`

## Optional Docker Compose (SQLite / PostgreSQL / MySQL)

```bash
# Default container (SQLite)
docker compose up --build -d

# Start optional PostgreSQL 17 or MySQL 8.4 services
docker compose --profile postgres up -d postgres
docker compose --profile mysql up -d mysql
```

## Optional Channels & MCP

Configure these variables in `webhook/.env` (see [webhook/.env.example](webhook/.env.example)):

- **LLM:** `GOOGLE_API_KEY`, `GOOGLE_MODEL`, `GOOGLE_TEMPERATURE`.
- **Meta WhatsApp Cloud API:** `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`.
- **Telegram Bot API:** `TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`.
- **External MCP Servers:** `MCP_SERVERS_JSON` (optional JSON object; connection failures log a warning and degrade gracefully).

## Quality Checks & Fitness Functions

```bash
cd webhook
ruff check src tests
lint-imports
pytest
```

Unit and integration tests inject mock LLM and messaging providers, so they run offline with zero API keys.

## License

Licensed under the [Apache License 2.0](LICENSE.md).
