from datetime import datetime, UTC
from decimal import Decimal
from src.infrastructure.database.models import BudgetModel


class PostgresBudgetRepository:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def set_budget(self, chat_id: str, category: str, limit_amount: Decimal) -> None:
        with self._session_factory() as session:
            record = session.get(BudgetModel, (chat_id, category))
            if record:
                record.limit_amount = limit_amount
                record.updated_at = datetime.now(UTC)
            else:
                session.add(BudgetModel(chat_id=chat_id, category=category, limit_amount=limit_amount))
            session.commit()

    def get_budget(self, chat_id: str, category: str) -> Decimal | None:
        with self._session_factory() as session:
            record = session.get(BudgetModel, (chat_id, category))
            return Decimal(str(record.limit_amount)) if record else None

    def get_all(self, chat_id: str) -> dict[str, Decimal]:
        with self._session_factory() as session:
            records = session.query(BudgetModel).filter_by(chat_id=chat_id).all()
            return {r.category: Decimal(str(r.limit_amount)) for r in records}
