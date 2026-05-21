from dataclasses import dataclass


@dataclass(frozen=True)
class IncomingMessage:
    id: str
    session_id: str
    chat_id: str
    body: str
    type: str
    from_me: bool
    is_group: bool
    sender_phone: str = ""

    def is_echoable(self) -> bool:
        return not self.from_me and self.type == "chat" and bool(self.body.strip())
