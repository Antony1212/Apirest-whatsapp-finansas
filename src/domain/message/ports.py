from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.message.entities import IncomingMessage


class MessageSender(ABC):
    @abstractmethod
    async def send_text(self, session_id: str, chat_id: str, text: str) -> None: ...


class MessageRepository(ABC):
    @abstractmethod
    async def save(self, message: "IncomingMessage") -> None: ...
