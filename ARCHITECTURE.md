# ARCHITECTURE.md — Sakura Bistro Omnichannel Agent Harness

> Arquitectura del monorepo **Sakura Bistro** (proyecto de demostración open-source bajo licencia Apache 2.0).
> Detalle interno del servicio principal: [./webhook/ARCHITECTURE.md](./webhook/ARCHITECTURE.md).

---

## 1. Definición del Problema y Restricciones

### Problema de negocio
Los comercios (como un restaurante) necesitan atender comensales de forma rápida y consistente en múltiples canales de mensajería (**WhatsApp**, **Telegram** y **Web**) sin duplicar lógica de negocio ni acoplarse a un único proveedor de IA, base de datos o canal.

Este proyecto actúa como un **middleware / Agent Harness omnicanal**: recibe mensajes desde distintos canales, los normaliza y los enruta hacia un agente extensible mediante **tools nativas, plugins y servidores MCP (Model Context Protocol)**.

### Actores y casos de uso críticos
| Actor | Canal | Casos de uso críticos |
| :--- | :--- | :--- |
| **Comensal (Cliente)** | WhatsApp Cloud API, Telegram, Web (`/`) | 1. Resolver dudas generales (horarios, dirección, políticas). 2. Consultar menú y disponibilidad. 3. Agregar/modificar ítems en carrito y confirmar pedido. |
| **Administrador Demo** | Panel Web (`/admin`) | 4. Iniciar sesión demo y gestionar la base de conocimiento: subir múltiples PDFs y notas de texto sobre el menú o información general, listarlos, editarlos y eliminarlos. |
| **Desarrollador / Evaluador** | Local (`venv`) o `docker-compose` | 5. Levantar la demo en minutos con SQLite por defecto, intercambiar adaptadores (PostgreSQL/MySQL, LLM, MCP) o agregar un nuevo servicio en el monorepo (ej. `admin-web/`). |

### Restricciones reales
- **Alcance de portafolio:** Proyecto corto, funcional y claro para demostrar dominio de **Arquitectura Hexagonal**, extensibilidad de agentes e ingeniería limpia.
- **Separación de roles:** El agente conversacional atiende **exclusivamente a clientes**; no expone tools administrativas ni requiere login de comensales.
- **Aranque sin fricción:** SQLite por defecto vía `venv` (sin requerir Docker ni build de Node para probar la demo), con `docker-compose` opcional para PostgreSQL/MySQL.
- **Identidad pública:** Marca ficticia (*Sakura Bistro*), cero credenciales o referencias privadas en Git, preparado para licencia Apache 2.0.
- **Monorepo preparado para crecer:** Hoy solo existe `./webhook/`, pero la raíz queda estructurada para añadir carpetas independientes en el futuro (ej. `./admin-web/`).

---

## 2. Principios Rectores y *Trade-offs*

| Prioridad | Atributo de Calidad | Cómo se materializa | *Trade-off* aceptado |
| :--- | :--- | :--- | :--- |
| 1 | **Versatilidad omnicanal** | Un mismo caso de uso (`ProcessIncomingMessage`) sirve a WhatsApp Cloud API, Telegram y Web Chat. | Capa adicional de traducción payload externo a `ChannelMessage`. |
| 2 | **Flexibilidad de proveedores** | Puertos (`Protocol`) para LLM, repositorios (SQLite/PostgreSQL/MySQL), checkpointer, mensajería, PDF, storage y MCP. | Mayor número de interfaces y archivos que un script monolítico. |
| 3 | **Simplicidad operativa local** | Un solo proceso FastAPI sirve API, webhooks, landing/chat mobile-first (`/`) y panel admin demo (`/admin`) con SQLite por defecto. | Sin frontend Next.js separado en la v1 (se puede agregar como nuevo servicio en el monorepo). |
| 4 | **Seguridad por separación** | Firma HMAC (`X-Hub-Signature-256`) en Meta WhatsApp Cloud API, validación de `hub.challenge`, y admin aislado en `/admin` fuera del grafo del agente. | Gestión de conocimiento requiere usar el panel o endpoint `/api/v1/admin/knowledge`. |

---

## 3. Estilo Arquitectónico (Macro e Interno)

- **Nivel Macro — Monorepo / Monolito Modular:**
  Un único servicio desplegable (`./webhook/`) hoy, organizado como monorepo para incorporar futuros servicios (por ejemplo `./admin-web/`) sin reestructurar el repositorio.
  *Alternativa descartada:* Microservicios. No existe escala independiente ni equipo distribuido que justifique sobrecarga de red o múltiples pipelines en esta etapa.

- **Nivel Interno — Arquitectura Hexagonal (*Ports & Adapters*):**
  El núcleo (`domain/` y `application/`) no conoce FastAPI, SQLAlchemy, LangGraph, Meta ni Telegram. Toda integración externa entra o sale por un puerto definido en `domain/ports/`.
  *Alternativa descartada:* Arquitectura de 3 Capas acoplada. Aunque es más breve, no demuestra con la misma claridad el desacople *plug-and-play* necesario para un harness omnicanal con múltiples canales, bases de datos y servidores MCP.

---

## 4. Stack, Paradigma, SOLID y Patrones

- **Stack base:** Python 3.11+, FastAPI, SQLAlchemy 2.0 + Alembic (drivers para `sqlite`, `postgresql+psycopg`, `mysql+pymysql`), LangGraph (motor del Agent Harness), `pypdf` para ingesta PDF, adaptador MCP opcional (`langchain-mcp-adapters`), y UI Web estática (HTML5 + CSS moderno mobile-first + JS vanilla) servida por FastAPI.
- **Paradigma:** Programación Orientada a Objetos guiada por contratos (`typing.Protocol`, `dataclasses`) y esquemas Pydantic v2 únicamente en los límites HTTP/configuración.
- **SOLID aterrizado:**
  - **S (Single Responsibility):** Cada adaptador de canal solo traduce HTTP a `ChannelMessage`; cada repositorio persiste una sola entidad agregada.
  - **O (Open/Closed):** Añadir un canal (ej. Facebook Messenger), un motor de BD o un servidor MCP implica crear un adaptador nuevo sin tocar `domain/` ni `application/`.
  - **L (Liskov Substitution):** SQLite, PostgreSQL y MySQL satisfacen el mismo contrato de repositorio y memoria conversacional.
  - **I (Interface Segregation):** Puertos granulares (`MenuRepository`, `CartRepository`, `OrderRepository`, `KnowledgeRepository`) en lugar de un repositorio monolítico.
  - **D (Dependency Inversion):** El *composition root* (`src/config/container.py`) inyecta implementaciones concretas según variables de entorno.
- **Patrones de datos y migraciones:**
  - `Repository`, `Unit of Work` y `DTO / Schema Boundary`.
  - **Migraciones versionadas y reversibles con Alembic** bajo estrategia *Expand & Contract* (`upgrade` / `downgrade`). Queda prohibido ejecutar `init_db()` o llamadas a embeddings al importar módulos.
- **Patrones de aplicación:** `Dependency Injection`, `Adapter`, `Strategy` (selección de BD/LLM/canal por entorno) y `Tool / Plugin / MCP Registry` (solo tools de cliente).

---

## 5. Calidad Evolutiva (Fitness Functions) y Cloud-Ready (12-Factor)

### Fitness Functions automatizables
- **Fronteras de capas (`import-linter`):**
  - `src.domain` no puede importar `src.application`, `src.adapters`, `fastapi`, `sqlalchemy`, `langgraph` ni SDKs externos.
  - `src.application` no puede importar `src.adapters`.
- **Acoplamiento circular:** `cycles = 0`.
- **Balance Abstracción vs. Inestabilidad (`A / I / D` de Robert C. Martin):**
  - `I = Ce / (Ca + Ce)`, `A = Na / Nc`, `D = |A + I - 1|`.
  - Umbral guía: `D <= 0.30` en `domain/`, `D <= 0.35` en `application/`, alerta de revisión si `D > 0.50`.
- **Verificación técnica:** `ruff check`, `mypy` (o `pyright`) y `pytest` usando mocks de `LLMProviderPort` (sin consumir API keys reales en tests unitarios).

### Preparación Cloud-Ready (12-Factor)
- **Archivos detrás de `StoragePort`:** Disco local en desarrollo hoy, intercambiable por S3 / Cloudflare R2 en producción.
- **Proceso *stateless*:** Carrito, pedidos, conocimiento y checkpoints conversacionales viven en base de datos, nunca en memoria del proceso.
- **Configuración por entorno:** Todo secreto o parámetro se lee de variables de entorno documentadas en `.env.example`.
- **Observabilidad y salud:** Logs estructurados a `stdout` y endpoint `GET /api/health` que valida conectividad real de BD y estado del harness.

---

## 6. Diagramas C4 y Secuencia (Mermaid)

### C4 Nivel 1 — Diagrama de Contexto
```mermaid
flowchart TB
    Customer["Comensal (Cliente)"]
    Admin["Administrador Demo"]

    System["Sakura Bistro Omnichannel Agent Harness"]

    Meta["Meta WhatsApp Cloud API"]
    Telegram["Telegram Bot API"]
    LLM["Proveedor LLM (Gemini / configurable)"]
    MCP["Servidores MCP y Plugins Externos"]

    Customer -->|"Envia dudas, consultas y pedidos"| Meta
    Customer -->|"Envia mensajes"| Telegram
    Customer -->|"Chatea en landing mobile-first"| System
    Admin -->|"Gestiona PDFs y notas de conocimiento"| System

    Meta -->|"Webhook oficial (HTTPS + HMAC)"| System
    Telegram -->|"Webhook Bot API"| System
    System -->|"Respuestas salientes"| Meta
    System -->|"Respuestas salientes"| Telegram
    System -->|"Inferencia y embeddings"| LLM
    System -->|"Invoca tools externas"| MCP
```

### C4 Nivel 2 — Diagrama de Contenedores
```mermaid
flowchart TB
    subgraph Repo["Monorepo restaurant-agent"]
        Webhook["webhook/ (FastAPI + LangGraph Harness + Web UI + Admin UI)"]
        FutureAdmin["admin-web/ (Futuro servicio opcional)"]
    end

    DB["Base de Datos (SQLite default / PostgreSQL / MySQL)"]
    Storage["Almacenamiento de PDFs (Local Storage / S3 futuro)"]
    ExtLLM["Proveedor LLM"]
    ExtMCP["Servidores MCP"]

    Webhook -->|"SQLAlchemy 2.0 + Checkpointer"| DB
    Webhook -->|"StoragePort"| Storage
    Webhook -->|"LLMProviderPort"| ExtLLM
    Webhook -->|"ToolRegistryPort / MCP"| ExtMCP
    FutureAdmin -.->|"API REST /api/v1/admin"| Webhook
```

### C4 Nivel 3 — Componentes e Inversión de Dependencias (Hexagonal)
```mermaid
flowchart LR
    subgraph Inbound["adapters/inbound"]
        WA["WhatsApp Cloud Webhook"]
        TG["Telegram Webhook"]
        Web["Web Chat UI y REST API"]
        Adm["Admin UI y Knowledge API"]
    end

    subgraph App["application"]
        UC["Use Cases (Chat, Pedidos, Conocimiento)"]
        Harness["Agent Harness + ToolRegistry"]
    end

    subgraph Domain["domain (Núcleo Puro)"]
        Entities["Entities y Value Objects"]
        Ports["Inbound y Outbound Ports (Protocol)"]
    end

    subgraph Outbound["adapters/outbound"]
        DBOut["Persistence (SQLite / Postgres / MySQL)"]
        Mem["ConversationMemoryPort"]
        LLMOut["LLM Provider Adapter"]
        MCPOut["MCP Client Adapter"]
        MsgOut["Meta / Telegram Clients"]
        PDFOut["PDF Parser y Storage Adapter"]
    end

    WA --> UC
    TG --> UC
    Web --> UC
    Adm --> UC
    UC --> Harness
    UC --> Ports
    Harness --> Ports
    UC --> Entities
    DBOut --> Ports
    Mem --> Ports
    LLMOut --> Ports
    MCPOut --> Ports
    MsgOut --> Ports
    PDFOut --> Ports
```

### Secuencia 1 — Flujo de Cliente Omnicanal
```mermaid
sequenceDiagram
    actor C as Comensal
    participant Ch as Canal (WhatsApp / Telegram / Web)
    participant In as Inbound Adapter
    participant UC as ProcessIncomingMessage
    participant H as Agent Harness (LangGraph)
    participant T as ToolRegistry / MCP
    participant DB as Repositories + MemoryPort

    C->>Ch: Envia mensaje ("Quiero ver rolls y agregar 1")
    Ch->>In: POST webhook o /api/v1/chat
    In->>In: Valida firma (si aplica) y normaliza ChannelMessage
    In->>UC: execute(ChannelMessage)
    UC->>H: invoke(thread_id, message)
    H->>DB: Carga historial (ConversationMemoryPort)
    H->>T: Ejecuta tools (menu, carrito, conocimiento, MCP)
    T->>DB: Consulta menu/conocimiento y actualiza carrito
    DB-->>T: Resultado
    T-->>H: Tool output
    H->>DB: Persiste checkpoint
    H-->>UC: Respuesta textual limpia
    UC-->>In: OutboundMessage
    In-->>Ch: Envia respuesta al canal (si es webhook externo)
    Ch-->>C: Respuesta entregada
```

### Secuencia 2 — Ingesta de Conocimiento (Admin Demo)
```mermaid
sequenceDiagram
    actor A as Administrador Demo
    participant UI as Panel /admin
    participant API as Admin Knowledge Adapter
    participant UC as IngestKnowledgeUseCase
    participant ST as StoragePort
    participant PDF as DocumentParserPort
    participant DB as KnowledgeRepository

    A->>UI: Inicia sesion demo
    UI->>API: POST /api/v1/admin/login
    API-->>UI: Token / Sesion demo
    A->>UI: Sube PDF o crea nota de texto
    UI->>API: POST /api/v1/admin/knowledge
    API->>UC: execute(archivo o texto, metadata)
    UC->>ST: Guarda archivo original (si es PDF)
    UC->>PDF: Extrae texto estructurado
    PDF-->>UC: Contenido textual
    UC->>DB: Persiste documento/nota (versionado)
    DB-->>UC: Registro creado
    UC-->>API: DTO de respuesta
    API-->>UI: Lista actualizada de conocimiento
```

---

## 7. Siguientes Pasos (Cadena de Skills)

1. **`software-factory-harness`**: Configurado en `./AGENTS.md`, `./.agents/` y memoria local `./02-docs/` (ignorada en Git).
2. **`changelog-generator`**: Usar al cerrar cada hito (por ejemplo, `SPEC-001` refactorización Hexagonal) en `CHANGELOG.md` bajo Keep a Changelog 1.1.0.
