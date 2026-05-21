import asyncio
import logging
from src.domain.message.entities import IncomingMessage
from src.domain.message.ports import MessageRepository
from src.infrastructure.database.models import MessageModel

logger = logging.getLogger(__name__)


class PostgresMessageRepository(MessageRepository):
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    async def save(self, message: IncomingMessage) -> None:
        await asyncio.to_thread(self._save_sync, message)

    def _save_sync(self, message: IncomingMessage) -> None:
        with self._session_factory() as session:
            record = MessageModel(
                openwa_id=message.id,
                session_id=message.session_id,
                chat_id=message.chat_id,
                phone=message.sender_phone or None,
                body=message.body,
                type=message.type,
                from_me=message.from_me,
                is_group=message.is_group,
            )
            session.add(record)
            session.commit()
            logger.debug("Message saved | chat=%s | openwa_id=%s", message.chat_id, message.id)
