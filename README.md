# Chat de Restaurante - IQISSMexico

Este repositorio contiene la plataforma del Asistente Virtual Inteligente para restaurantes de **IQISSMexico**. El objetivo del proyecto es permitir la interacción automatizada de los comensales con el restaurante a través de canales de mensajería (como Telegram), facilitando la consulta de menús, toma de pedidos y gestión de carritos de compras.

## Arquitectura del Proyecto

El repositorio está organizado como un monorepo o proyecto multi-servicio, donde cada componente es un servicio independiente listo para ser desplegado.

### Microservicios Disponibles

1. **`webhook`**: 
   - Implementado en **Python 3.11** utilizando **FastAPI** y **LangGraph**.
   - Integra un agente inteligente para responder consultas, buscar platillos en el menú de manera semántica, gestionar carritos y registrar pedidos en bases de datos (SQLite/PostgreSQL).
   - Para más detalles técnicos de este servicio, consulte su propio [README de Webhook](file:///Users/laclavees12345/code/iqissmexico/demos/chat_restaurante/webhook/README.md).

---

## Estructura del Repositorio

```
.
├── docker-compose.yml     # Orquestador global para levantar los microservicios (Coolify)
├── .gitignore             # Configuración de exclusión de Git global
├── LICENSE.md             # Licencia de uso exclusiva y privada de la empresa
├── README.md              # Documentación general (este archivo)
└── webhook/               # Directorio del microservicio de Webhook y Agente
```

---

## Despliegue en Producción (Coolify)

Este proyecto está configurado para ser desplegado directamente desde la raíz utilizando **Coolify**:
- Coolify lee el archivo `docker-compose.yml` en la raíz.
- El servicio `webhook` se construye utilizando el contexto `./webhook` y su respectivo `Dockerfile`.
- Asegúrese de configurar las siguientes variables de entorno requeridas en la consola de administración de Coolify:
  - `GOOGLE_API_KEY`: API Key de Google Gemini para el procesamiento del lenguaje y generación de embeddings.
  - `TELEGRAM_BOT_TOKEN`: Token oficial de Telegram para el bot de atención al cliente.
  - `DATABASE_TYPE`: Definir como `postgres`.
  - `DATABASE_URL` / `POSTGRES_URI`: URL de conexión a la base de datos PostgreSQL de producción (inyectada automáticamente por Coolify al enlazar una base de datos).
