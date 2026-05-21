from typing import Any
from pydantic import BaseModel, Field


class IncomingMessageData(BaseModel):
    """Estructura del campo 'data' para el evento message.received."""

    id: str = ""
    from_field: str = Field("", alias="from")
    chatId: str = ""
    body: str = ""
    type: str = "chat"
    fromMe: bool = False
    isGroup: bool = False

    model_config = {"populate_by_name": True}


class WebhookPayload(BaseModel):
    """Payload completo que OpenWA envía a nuestro webhook."""

    event: str
    timestamp: str
    sessionId: str
    idempotencyKey: str
    deliveryId: str
    data: dict[str, Any] = {}
