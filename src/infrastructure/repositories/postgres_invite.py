import secrets
import string
from datetime import datetime, UTC
from src.infrastructure.database.models import InviteCodeModel


def _make_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    suffix = "".join(secrets.choice(alphabet) for _ in range(8))
    return f"INV-{suffix}"


class PostgresInviteRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def generate(self, admin_chat_id: str) -> str:
        code = _make_code()
        with self._session_factory() as session:
            session.add(InviteCodeModel(code=code, created_by=admin_chat_id))
            session.commit()
        return code

    def validate_and_use(self, code: str, chat_id: str) -> bool:
        with self._session_factory() as session:
            record = session.get(InviteCodeModel, code.strip().upper())
            if record is None or record.used_at is not None:
                return False
            record.used_at = datetime.now(UTC)
            record.used_by_chat_id = chat_id
            session.commit()
            return True

    def list_all(self, admin_chat_id: str) -> list[InviteCodeModel]:
        with self._session_factory() as session:
            records = (
                session.query(InviteCodeModel)
                .filter_by(created_by=admin_chat_id)
                .order_by(InviteCodeModel.created_at.desc())
                .all()
            )
            # expunge para usar fuera de sesión
            for r in records:
                session.expunge(r)
            return records
