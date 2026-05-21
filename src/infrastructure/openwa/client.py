import logging
import httpx
from src.domain.message.ports import MessageSender
from src.shared.config import Settings

logger = logging.getLogger(__name__)


class OpenWAClient(MessageSender):
    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.openwa_url.rstrip("/")
        self._headers = {
            "X-API-Key": settings.openwa_api_key,
            "Content-Type": "application/json",
        }

    async def send_text(self, session_id: str, chat_id: str, text: str) -> None:
        url = f"{self._base_url}/api/sessions/{session_id}/messages/send-text"
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                url,
                json={"chatId": chat_id, "text": text},
                headers=self._headers,
            )
            response.raise_for_status()
            logger.info("Echo sent to %s | session=%s", chat_id, session_id)
