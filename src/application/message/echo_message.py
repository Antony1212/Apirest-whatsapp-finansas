from src.domain.message.entities import IncomingMessage
from src.domain.message.ports import MessageSender, MessageRepository


class EchoMessageUseCase:
    def __init__(self, sender: MessageSender, repository: MessageRepository) -> None:
        self._sender = sender
        self._repository = repository

    async def execute(self, message: IncomingMessage) -> None:
        await self._repository.save(message)

        if not message.is_echoable():
            return

        await self._sender.send_text(message.session_id, message.chat_id, message.body)
