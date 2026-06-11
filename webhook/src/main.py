from fastapi import FastAPI
from src.endpoints.telegram import router as telegram_router

app = FastAPI(
    title="Sushi Midori Channel Webhooks API",
    description="Central webhook dispatcher service for multiple messaging channels (Telegram, WhatsApp, etc.) integrating with the LangGraph Agent."
)

# Mount webhook routers
app.include_router(telegram_router, prefix="/api/webhooks")

@app.get("/")
def read_root():
    return {"message": "Sushi Midori Webhook service is running."}
