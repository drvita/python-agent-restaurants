# Harness Protocol — Sakura Bistro

Este repositorio opera bajo el protocolo de **Fábrica de Desarrollo Agéntica**.

## 1. Lectura de Arquitectura y Navegación de Memoria
1. Lee primero [ARCHITECTURE.md](../../ARCHITECTURE.md) y [webhook/ARCHITECTURE.md](../../webhook/ARCHITECTURE.md) como fuente de verdad arquitectónica (Arquitectura Hexagonal + Monorepo).
2. Consulta `02-docs/INDEX.md` (ignorado en Git) y abre únicamente los nodos relacionados con la tarea.

## 2. Triage Inicial
- **Tarea Sencilla** (1–2 archivos, sin cambios de esquema/contratos/auth ni flujos UI complejos): ejecución directa + validación técnica del servicio.
- **Tarea Compleja** (múltiples archivos/servicios, migraciones Alembic, webhooks/auth/admin, nuevos adaptadores o flujos UI nuevos): activa la skill `architecture-reviewer` (`.agents/skills/architecture-reviewer/SKILL.md`).

## 3. Ciclo para Tareas Complejas
1. **Spec:** Crear `02-docs/specs/SPEC-XXX-slug/spec.md` a partir de `02-docs/specs/_TEMPLATE/`.
2. **Builder:** Implementar cambios respetando capas Hexagonales (`domain` ← `application` ← `adapters`) y ejecutar validaciones reales.
3. **Revisores Independientes:**
   - Subagente `research` (solo lectura): audita Seguridad y Arquitectura contra `ARCHITECTURE.md` y `webhook/ARCHITECTURE.md`.
   - Subagente `browser`: valida UX/UI en móvil y desktop cuando haya cambios en `/` o `/admin`.
4. **Evaluador (máx. 3 intentos):**
   - Si aprueba sin errores: cerrar spec, actualizar el nodo correspondiente en `02-docs/servicios/` y crear un **Conventional Commit** atómico solo con los archivos del SPEC (verificando con `git status --short` que `02-docs/`, `.env` y `*.sqlite` nunca entren en staging).
   - Si falla en el 3.er intento: detener y escalar al Ingeniero con diagnóstico exacto (sin hacer commit).
