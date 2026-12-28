# AGENTS.md — Sakura Bistro Omnichannel Agent Harness

- Dirígete al usuario como **Ingeniero**.
- Apégate a buenas prácticas de ingeniería salvo indicación explícita en contrario.

## Fuente de Verdad y Protocolo
- Arquitectura raíz del monorepo: [ARCHITECTURE.md](ARCHITECTURE.md)
- Arquitectura Hexagonal de `webhook/`: [webhook/ARCHITECTURE.md](webhook/ARCHITECTURE.md)
- Protocolo de trabajo y triage: [.agents/rules/harness-protocol.md](.agents/rules/harness-protocol.md)
- Memoria operativa (ignorada en Git): `02-docs/INDEX.md`

## Entornos de Ejecución
- **Desarrollo rápido (por defecto):** `venv` + SQLite en `webhook/`:
  ```bash
  cd webhook && source .venv/bin/activate
  alembic upgrade head
  python -m src.adapters.outbound.persistence.seed
  uvicorn src.config.main:app --reload --port 8000
  ```
- **Opcional con Docker / PostgreSQL / MySQL:**
  ```bash
  docker compose up --build -d
  docker compose --profile postgres up -d postgres
  docker compose --profile mysql up -d mysql
  ```

## Reglas Clave del Proyecto
- Arquitectura Hexagonal estricta: `adapters` → `application` → `domain` (cero frameworks en `domain/`).
- El agente conversacional atiende solo a **clientes**; la gestión de PDFs/notas vive exclusivamente en `/admin`.
- Nunca subas secretos, archivos `.sqlite`, ni `02-docs/` al repositorio.
