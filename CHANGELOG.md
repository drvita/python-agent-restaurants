# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-28

### Added
- Hexagonal Architecture core (`domain`, `application`, `adapters`, `config`) in `webhook/src/`.
- Pure domain entities, value objects (`ChannelType`, `Money`, `OrderStatus`, `KnowledgeSourceType`), and `Protocol` ports (inbound and outbound).
- Multi-engine SQLAlchemy 2.0 persistence (`sqlite`, `postgresql+psycopg`, `mysql+pymysql`) with reversible Alembic migrations (`0001_initial_schema`).
- Idempotent menu CSV seed script (`src.adapters.outbound.persistence.seed`).
- `LocalStorageAdapter` with strict path traversal protection and `PyPDFParserAdapter`.
- LangGraph-based `AgentHarnessRunner` with extensible customer-only `ToolRegistry` (zero admin tools exposed to the agent).
- Optional `MCPClientAdapter` loading external MCP tools from `MCP_SERVERS_JSON` with graceful degradation.
- Multi-backend `ConversationMemoryPort` adapters (`SqliteSaver`, `PostgresSaver`, and SQL/MySQL compatible checkpointer).
- Official Meta WhatsApp Cloud API webhook (`GET` `hub.challenge` verification + `POST` HMAC `X-Hub-Signature-256` validation) and outbound client.
- Telegram Bot API webhook (with `X-Telegram-Bot-Api-Secret-Token` validation) and outbound client.
- Public Web Chat endpoint (`POST /api/v1/chat`) and protected Admin Knowledge CRUD API (`/api/v1/admin/login`, `/api/v1/admin/knowledge`).
- Mobile-first Web Chat UI (`/`) and Admin Knowledge Panel (`/admin`) served directly by FastAPI with XSS-safe DOM rendering.
- Automated architectural fitness functions (`import-linter`), `ruff` configuration, and unit/integration test suites (`pytest`) using mocked LLM providers.
- Docker Compose profiles for optional PostgreSQL 17 and MySQL 8.4 databases.

### Changed
- Migrated project license to MIT.
- Updated `Dockerfile`, `docker-compose.yml`, and `.env.example` to use `src.config.main:app` and Alembic migrations.
- Rewrote root and service README documentation for fast local evaluation.

### Removed
- Legacy non-hexagonal modules (`webhook/src/endpoints/`, `webhook/src/lib/`, `webhook/src/agent/`, `webhook/src/main.py`, `webhook/langgraph.json`).
