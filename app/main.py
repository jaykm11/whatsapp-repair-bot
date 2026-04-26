"""
WhatsApp Home Repair AI Agent - FastAPI Application
Main entry point with webhook endpoints
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from app.config import settings
from app.models import WebhookEvent
from app.services.agent import process_message

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Validate configuration and log startup status."""
    missing = [
        name for name, value in {
            "WHATSAPP_TOKEN": settings.whatsapp_token,
            "PHONE_NUMBER_ID": settings.phone_number_id,
            "VERIFY_TOKEN": settings.verify_token,
            "GEMINI_API_KEY": settings.gemini_api_key,
        }.items()
        if not value
    ]
    if missing:
        logger.error("Missing required credentials: %s — API calls will fail.", missing)
    else:
        logger.info("All credentials loaded. Service ready.")
    yield


app = FastAPI(
    title="WhatsApp Home Repair AI Agent",
    description="AI-powered household issue diagnosis via WhatsApp",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """Root endpoint - health check"""
    return {"status": "healthy", "service": "WhatsApp Home Repair AI Agent"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "whatsapp-repair-bot",
        "version": "1.0.0"
    }


@app.get("/webhook")
async def verify_webhook(
    mode: str = Query(None, alias="hub.mode"),
    challenge: str = Query(None, alias="hub.challenge"),
    verify_token: str = Query(None, alias="hub.verify_token")
):
    """
    Webhook verification endpoint for Meta WhatsApp Cloud API
    Meta sends a GET request with mode, challenge, and verify_token
    """
    logger.info(f"Webhook verification request received: mode={mode}")

    if mode == "subscribe" and verify_token == settings.verify_token:
        logger.info("Webhook verified successfully")
        return PlainTextResponse(content=challenge, status_code=200)
    else:
        logger.warning("Webhook verification failed - token mismatch")
        raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def handle_webhook(request: Request):
    """
    Webhook endpoint for receiving WhatsApp messages
    Meta sends POST requests with message data
    """
    try:
        # Parse the incoming JSON payload
        body = await request.json()
        logger.info(f"Webhook received: {body}")

        # Validate and parse using Pydantic model
        event = WebhookEvent(**body)

        # Process messages asynchronously (fire and forget)
        for entry in event.entry:
            for change in entry.changes:
                if change.value.messages:
                    for message in change.value.messages:
                        # Extract sender phone number
                        sender = message.from_

                        # Process message in background
                        asyncio.create_task(process_message(message, sender))

        # Return 200 immediately (Meta requires fast response)
        return JSONResponse(content={"status": "received"}, status_code=200)

    except Exception as e:
        logger.error(f"Error processing webhook: {e}", exc_info=True)
        # Still return 200 to Meta to avoid retries
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=200)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.port,
        log_level=settings.log_level.lower()
    )
