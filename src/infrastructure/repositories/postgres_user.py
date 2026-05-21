from src.infrastructure.database.models import UserModel


class PostgresUserRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def is_new(self, chat_id: str) -> bool:
        with self._session_factory() as session:
            return session.get(UserModel, chat_id) is None

    def register(self, chat_id: str, phone: str = "") -> None:
        with self._session_factory() as session:
            session.add(UserModel(chat_id=chat_id, phone=phone or None))
            session.commit()
