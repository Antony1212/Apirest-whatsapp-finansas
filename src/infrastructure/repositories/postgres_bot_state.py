import logging
from datetime import datetime, timedelta, timezone
from src.infrastructure.database.models import BotStateModel

logger = logging.getLogger(__name__)

# TTL por tipo de estado
_TTL_MINUTES = {
    "pending_auth": 1440,    # 24 horas
    "pending_confirmation": 30,
    "last_expense_list": 60,
}


class PostgresBotStateRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def load_all(self) -> dict[str, dict[str, dict]]:
        """Carga todos los estados vigentes al iniciar. Retorna {state_type: {chat_id: data}}"""
        now = datetime.now(timezone.utc)
        result: dict[str, dict[str, dict]] = {}
        with self._session_factory() as session:
            records = session.query(BotStateModel).filter(BotStateModel.expires_at > now).all()
            for r in records:
                result.setdefault(r.state_type, {})[r.chat_id] = r.data
        logger.info("Bot states loaded | count=%d", len(records))
        return result

    def save(self, chat_id: str, state_type: str, data: dict) -> None:
        ttl = _TTL_MINUTES.get(state_type, 60)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=ttl)
        with self._session_factory() as session:
            record = session.get(BotStateModel, (chat_id, state_type))
            if record:
                record.data = data
                record.expires_at = expires_at
            else:
                session.add(BotStateModel(
                    chat_id=chat_id, state_type=state_type,
                    data=data, expires_at=expires_at,
                ))
            session.commit()

    def delete(self, chat_id: str, state_type: str) -> None:
        with self._session_factory() as session:
            record = session.get(BotStateModel, (chat_id, state_type))
            if record:
                session.delete(record)
                session.commit()
