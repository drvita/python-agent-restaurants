---
name: architecture-reviewer
description: >-
  Orquesta el ciclo Spec -> Builder -> Revisores -> Evaluador (max 3 intentos)
  para cambios complejos en el monorepo Sakura Bistro (servicio webhook/).
---

# Architecture Reviewer — Sakura Bistro (`webhook/`)

## Paso 0: Contexto y Triage
1. Lee `ARCHITECTURE.md`, `webhook/ARCHITECTURE.md` y `02-docs/INDEX.md` (selectivamente).
2. Confirma que la tarea es compleja (migraciones Alembic, nuevos puertos/adaptadores, webhooks, auth/admin o flujos UI).

## Paso 1: Crear Especificación
Crea `02-docs/specs/SPEC-XXX-slug/` copiando las plantillas de `02-docs/specs/_TEMPLATE/`.

## Paso 2: Builder y Validación Técnica
Implementa los cambios en `webhook/` respetando Arquitectura Hexagonal y ejecuta:
```bash
# Calidad, fronteras y pruebas unitarias (una vez configurados en pyproject.toml)
ruff check webhook/src
lint-imports
pytest webhook/tests
# Salud del servicio en ejecución
curl -sf http://localhost:8000/api/health
```

## Paso 3: Revisores Independientes
- **`research` (Seguridad y Arquitectura):** Verifica contra `webhook/ARCHITECTURE.md`:
  - `src/domain` sin imports de frameworks externos.
  - Firma HMAC `X-Hub-Signature-256` en `POST /api/webhooks/whatsapp` y verificación `GET hub.challenge`.
  - Separación cliente (agente) vs. admin (`/api/v1/admin/*`).
  - Migraciones Alembic reversibles (`upgrade`/`downgrade`).
  - Registra dictamen en `review-seguridad.md`.
- **`browser` (UX/UI):** Solo si se modificaron `/` o `/admin`, prueba en viewport móvil y desktop y registra en `review-ux-ui.md`.

## Paso 4: Evaluador (máx. 3 intentos)
Actualiza `evaluacion.md` comparando evidencia contra cada criterio de `spec.md`.
- Si todo pasa sin errores:
  1. Verifica `git status --short` para confirmar que `02-docs/`, `.env` y `*.sqlite` no están en staging.
  2. Crea un Conventional Commit atómico solo con los archivos del SPEC:
     ```bash
     git add <archivos-del-spec> && git commit -m "<tipo>(webhook): <resumen> (SPEC-XXX)"
     ```
  3. Registra el hash del commit en `evaluacion.md`, marca `APROBADO` y actualiza `02-docs/servicios/webhook.md` y `02-docs/INDEX.md`.
- Si falla y el intento es `< 3`: devolver al Builder con hallazgos concretos (sin commit).
- Si falla en el intento `3`: marcar `REQUIERE_INTERVENCION_HUMANA` y escalar al Ingeniero (sin commit).
