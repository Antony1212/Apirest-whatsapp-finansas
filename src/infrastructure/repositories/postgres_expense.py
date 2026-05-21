from decimal import Decimal
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo
from sqlalchemy import func
from src.domain.expense.entities import Expense
from src.domain.expense.ports import ExpenseRepository
from src.infrastructure.database.models import ExpenseModel


class PostgresExpenseRepository(ExpenseRepository):
    def __init__(self, session_factory, tz: str = "America/Lima") -> None:
        self._session_factory = session_factory
        self._tz = ZoneInfo(tz)

    def save(self, expense: Expense) -> None:
        with self._session_factory() as session:
            session.add(ExpenseModel(
                id=expense.id,
                chat_id=expense.chat_id,
                amount=expense.amount,
                category=expense.category,
                description=expense.description,
            ))
            session.commit()

    def find_by_chat(self, chat_id: str, category: Optional[str] = None, period: Optional[str] = None) -> list[Expense]:
        with self._session_factory() as session:
            q = session.query(ExpenseModel).filter_by(chat_id=chat_id)
            if category:
                q = q.filter_by(category=category.lower())
            start = self._period_start(period, self._tz)
            if start:
                q = q.filter(ExpenseModel.created_at >= start)
            end = self._period_end(period, self._tz)
            if end:
                q = q.filter(ExpenseModel.created_at < end)
            records = q.order_by(ExpenseModel.created_at.desc()).all()
            return [self._to_entity(r) for r in records]

    @staticmethod
    def _period_start(period: Optional[str], tz: ZoneInfo) -> Optional[datetime]:
        if not period:
            return None
        now_local = datetime.now(tz)
        if period == "today":
            local_start = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "week":
            local_start = (now_local - timedelta(days=now_local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "month":
            local_start = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif period == "last_month":
            first_of_current = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            prev_month_last_day = first_of_current - timedelta(days=1)
            local_start = prev_month_last_day.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            return None
        return local_start.astimezone(timezone.utc)

    @staticmethod
    def _period_end(period: Optional[str], tz: ZoneInfo) -> Optional[datetime]:
        if period != "last_month":
            return None
        now_local = datetime.now(tz)
        local_end = now_local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return local_end.astimezone(timezone.utc)

    def sum_by_category(self, chat_id: str, period: Optional[str] = None) -> dict[str, Decimal]:
        with self._session_factory() as session:
            q = (
                session.query(ExpenseModel.category, func.sum(ExpenseModel.amount))
                .filter_by(chat_id=chat_id)
            )
            start = self._period_start(period, self._tz)
            if start:
                q = q.filter(ExpenseModel.created_at >= start)
            end = self._period_end(period, self._tz)
            if end:
                q = q.filter(ExpenseModel.created_at < end)
            rows = q.group_by(ExpenseModel.category).all()
            return {row[0]: Decimal(str(row[1])) for row in rows}

    def delete_by_id(self, expense_id: str):
        with self._session_factory() as session:
            record = session.get(ExpenseModel, expense_id)
            if record is None:
                return None
            expense = self._to_entity(record)
            session.delete(record)
            session.commit()
            return expense

    def delete_last(self, chat_id: str):
        with self._session_factory() as session:
            record = (
                session.query(ExpenseModel)
                .filter_by(chat_id=chat_id)
                .order_by(ExpenseModel.created_at.desc())
                .first()
            )
            if record is None:
                return None
            expense = self._to_entity(record)
            session.delete(record)
            session.commit()
            return expense

    @staticmethod
    def _to_entity(r: ExpenseModel) -> Expense:
        return Expense(
            id=r.id,
            chat_id=r.chat_id,
            amount=Decimal(str(r.amount)),
            category=r.category,
            description=r.description,
            created_at=r.created_at,
        )
