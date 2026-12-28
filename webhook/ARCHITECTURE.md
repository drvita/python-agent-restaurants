# webhook/ARCHITECTURE.md — Contrato Arquitectónico del Servicio Principal

> Complementa [../ARCHITECTURE.md](../ARCHITECTURE.md). Define la estructura interna **Hexagonal (*Ports & Adapters*)**, contratos de puertos, endpoints y reglas de validación del servicio `webhook/`.

---

## 1. Estructura Objetivo de Módulos

```text
webhook/
├── alembic/                    # Migraciones versionadas y reversibles (Expand & Contract)
├── alembic.ini
├── pyproject.toml              # Config de ruff, pytest, mypy e import-linter
├── requirements.txt
├── storage/                    # Datos locales demo (menu.csv seed, PDFs subidos, demo.sqlite ignorado)
├── static/                     # UI Web ligera mobile-first (landing + chat tipo WhatsApp + /admin)
└── src/
    ├── domain/                 # CERO dependencias de frameworks ni SDKs externos
    │   ├── entities/           # ChannelMessage, MenuItem, Cart, CartItem, Order, KnowledgeDocument
    │   ├── value_objects/      # ChannelType, Money, OrderStatus, KnowledgeSourceType
    │   └── ports/
    │       ├── inbound/        # ProcessIncomingMessagePort, ManageKnowledgePort, HealthCheckPort
    │       └── outbound/       # Repositorios, LLM, Harness/MCP, Messaging, Memory, PDF, Storage
    ├── application/
    │   ├── use_cases/          # ProcessIncomingMessage, ManageCart, PlaceOrder, ManageKnowledge
    │   └── harness/            # AgentHarnessRunner, ToolRegistry (tools nativas cliente + MCP opcional)
    ├── adapters/
    │   ├── inbound/
    │   │   ├── webhooks/       # whatsapp_cloud.py (Meta oficial), telegram.py
    │   │   ├── api/            # chat.py, admin_auth.py, admin_knowledge.py, health.py
    │   │   └── web/            # Rutas para servir landing/chat (/) y panel demo (/admin)
    │   └── outbound/
    │       ├── persistence/    # SQLAlchemy 2.0 (SQLite / PostgreSQL / MySQL) + modelos + repos + UoW
    │       ├── memory/         # Checkpointers (SQLiteSaver, PostgresSaver, adaptador MySQL/SQL)
    │       ├── llm/            # GeminiAdapter (intercambiable vía LLMProviderPort)
    │       ├── mcp/            # MCPClientAdapter opcional para tools externas
    │       ├── messaging/      # MetaWhatsAppClient, TelegramBotClient
    │       ├── documents/      # PyPDFParserAdapter
    │       └── storage/        # LocalStorageAdapter (intercambiable por S3/R2)
    └── config/
        ├── settings.py         # Pydantic Settings (100% env vars)
        ├── container.py        # Composition Root (Dependency Injection)
        └── main.py             # App FastAPI + lifespan + montaje de routers y estáticos
```

---

## 2. Catálogo de Puertos (`src/domain/ports/`)

| Dirección | Puerto (`Protocol`) | Responsabilidad |
| :--- | :--- | :--- |
| Inbound | `ProcessIncomingMessagePort` | Recibe un `ChannelMessage` normalizado y devuelve la respuesta textual del agente. |
| Inbound | `ManageKnowledgePort` | Crear, listar, actualizar y eliminar múltiples PDFs y notas de texto del restaurante. |
| Outbound | `MenuRepository` | Consultar platillos, buscar por texto/similitud y validar disponibilidad. |
| Outbound | `CartRepository` | Gestionar ítems por `thread_id` (agregar, actualizar cantidad, vaciar). |
| Outbound | `OrderRepository` | Registrar pedidos confirmados e ítems de orden. |
| Outbound | `KnowledgeRepository` | Persistir y consultar documentos PDF extraídos y notas de texto activas. |
| Outbound | `ConversationMemoryPort` | Cargar y persistir el estado conversacional por `thread_id` (checkpointer desacoplado). |
| Outbound | `LLMProviderPort` | Proveer el modelo de chat (y embeddings opcionales) sin exponer SDKs al núcleo. |
| Outbound | `ToolRegistryPort` | Registrar tools nativas de **solo cliente** (dudas, menú, carrito, pedido) y plugins/MCP externos. |
| Outbound | `MessagingGatewayPort` | Enviar respuestas hacia canales externos (Meta WhatsApp Cloud API, Telegram Bot API). |
| Outbound | `DocumentParserPort` | Extraer texto limpio desde archivos PDF o contenido plano. |
| Outbound | `StoragePort` | Guardar, leer y eliminar archivos binarios (local hoy, S3/R2 mañana). |

---

## 3. Adaptadores de Base de Datos (Multi-motor)

El motor se selecciona únicamente mediante la variable de entorno `DATABASE_TYPE` (`sqlite` | `postgres` | `mysql`) y `DATABASE_URL`:

| Motor | Rol | Driver SQLAlchemy | Checkpointer (`ConversationMemoryPort`) |
| :--- | :--- | :--- | :--- |
| **SQLite** *(default)* | Desarrollo rápido local con `venv` | `sqlite:///` | `SqliteSaver` (`langgraph-checkpoint-sqlite`) |
| **PostgreSQL** | Producción / `docker-compose` | `postgresql+psycopg://` | `PostgresSaver` (`langgraph-checkpoint-postgres`) |
| **MySQL** | Compatibilidad empresarial | `mysql+pymysql://` | Adaptador SQL compatible sobre tabla de checkpoints |

- **Regla estricta de inicialización:** Ningún módulo puede ejecutar DDL (`CREATE TABLE`), abrir conexiones ni invocar embeddings en tiempo de importación. Toda inicialización de esquema pasa por **Alembic** (`alembic upgrade head`).
- **Estrategia de migraciones:** *Expand & Contract* con funciones `upgrade()` y `downgrade()` probadas antes de eliminar columnas o tablas.

---

## 4. Contratos HTTP del Servicio

| Método | Ruta | Uso | Seguridad / Notas |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Estado del servicio, BD y harness | Público; valida conectividad real |
| `GET` | `/api/webhooks/whatsapp` | Verificación oficial de Meta (`hub.challenge`) | Valida `WHATSAPP_VERIFY_TOKEN` |
| `POST` | `/api/webhooks/whatsapp` | Recepción de mensajes WhatsApp Cloud API | Valida firma HMAC `X-Hub-Signature-256` con `WHATSAPP_APP_SECRET` |
| `POST` | `/api/webhooks/telegram` | Recepción de mensajes Telegram Bot API | Valida `X-Telegram-Bot-Api-Secret-Token` si está configurado |
| `POST` | `/api/v1/chat` | Chat directo desde la UI Web demo | Sin login de cliente; recibe `thread_id` y `message` |
| `GET` | `/` | Landing corta + emulador chat tipo WhatsApp | Mobile-first, sin login |
| `GET` | `/admin` | Panel demo de conocimiento (PDFs y notas) | Muestra credenciales demo copiables |
| `POST` | `/api/v1/admin/login` | Login demo (sin recuperación de contraseña) | Valida `ADMIN_DEMO_USER` / `ADMIN_DEMO_PASSWORD` y emite token firmado |
| `GET` | `/api/v1/admin/knowledge` | Listar PDFs y notas de texto cargados | Requiere sesión/token admin |
| `POST` | `/api/v1/admin/knowledge` | Subir PDF(s) o crear nota(s) de texto | Requiere sesión/token admin |
| `PUT` | `/api/v1/admin/knowledge/{id}` | Editar nota/metadatos de conocimiento | Requiere sesión/token admin |
| `DELETE` | `/api/v1/admin/knowledge/{id}` | Eliminar documento/nota y archivo asociado | Requiere sesión/token admin |

---

## 5. Reglas de Fitness Functions (`import-linter`)

```ini
[importlinter]
root_package = src

[importlinter:contract:hexagonal-layers]
name = Hexagonal Architecture Layer Boundaries
type = layers
layers =
    src.adapters
    src.application
    src.domain

[importlinter:contract:domain-purity]
name = Domain must not depend on external frameworks
type = forbidden
source_modules =
    src.domain
forbidden_modules =
    fastapi
    sqlalchemy
    langgraph
    langchain_core
    langchain_google_genai
    pypdf
    httpx
    requests
```

---

## 6. Diagrama de Dependencias Internas

```mermaid
flowchart TB
    Config["src/config (container.py / settings.py / main.py)"]
    Inbound["src/adapters/inbound (webhooks, api, web)"]
    Outbound["src/adapters/outbound (persistence, memory, llm, mcp, messaging, documents, storage)"]
    Application["src/application (use_cases, harness)"]
    Domain["src/domain (entities, value_objects, ports)"]

    Config --> Inbound
    Config --> Outbound
    Config --> Application
    Inbound --> Application
    Inbound --> Domain
    Outbound --> Domain
    Application --> Domain
```
