import logging
from fastapi import APIRouter, Request, HTTPException
from src.infrastructure.http.schemas.webhook import WebhookPayload, IncomingMessageData
from src.application.bot.bot_handler import BotHandler
from src.domain.message.entities import IncomingMessage
from src.shared.config import get_settings

router = APIRouter(prefix="/webhook", tags=["webhook"])
logger = logging.getLogger(__name__)


@router.post("")
async def receive_webhook(payload: WebhookPayload, request: Request) -> dict:
    settings = get_settings()
    if settings.openwa_api_key:
        incoming_key = request.headers.get("X-API-Key", "")
        if incoming_key != settings.openwa_api_key:
            logger.warning("Webhook rejected — invalid API key | ip=%s", request.client.host)
            raise HTTPException(status_code=401, detail="Invalid API key")

    logger.info("Webhook received | event=%s | session=%s", payload.event, payload.sessionId)

    if payload.event != "message.received":
        return {"status": "ignored", "event": payload.event}

    try:
        msg_data = IncomingMessageData(**payload.data)
    except Exception as exc:
        logger.warning("Could not parse message data: %s", exc)
        return {"status": "error", "detail": "invalid_message_data"}

    # Extrae solo los dígitos del campo "from" (ej: "51934823126@c.us" → "51934823126")
    raw_from = msg_data.from_field or msg_data.chatId
    sender_phone = raw_from.split("@")[0] if "@" in raw_from else raw_from

    message = IncomingMessage(
        id=msg_data.id,
        session_id=payload.sessionId,
        chat_id=msg_data.chatId,
        body=msg_data.body,
        type=msg_data.type,
        from_me=msg_data.fromMe,
        is_group=msg_data.isGroup,
        sender_phone=sender_phone,
    )

    message_repo = request.app.state.message_repo
    try:
        await message_repo.save(message)
    except Exception as exc:
        logger.warning("Could not save message | chat=%s | error=%s", message.chat_id, exc)

    bot: BotHandler = request.app.state.bot_handler
    try:
        await bot.handle(message)
    except Exception as exc:
        logger.error("Bot failed | chat=%s | error=%s", message.chat_id, exc)
        return {"status": "error", "detail": str(exc)}

    return {"status": "ok"}
