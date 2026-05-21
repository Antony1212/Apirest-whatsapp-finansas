from decimal import Decimal
from sqlalchemy import func
from src.domain.loan.entities import Loan, LoanDirection, LoanStatus
from src.domain.loan.ports import LoanRepository
from src.infrastructure.database.models import LoanModel


class PostgresLoanRepository(LoanRepository):
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    def save(self, loan: Loan) -> None:
        with self._session_factory() as session:
            session.add(LoanModel(
                id=loan.id,
                chat_id=loan.chat_id,
                direction=loan.direction.value,
                counterpart=loan.counterpart,
                amount=loan.amount,
                description=loan.description,
                status=loan.status.value,
            ))
            session.commit()

    def mark_paid(self, chat_id: str, counterpart: str, direction: str | None = None) -> int:
        with self._session_factory() as session:
            q = session.query(LoanModel).filter(
                LoanModel.chat_id == chat_id,
                func.lower(LoanModel.counterpart) == counterpart.lower(),
                LoanModel.status == "pending",
            )
            if direction:
                q = q.filter(LoanModel.direction == direction)
            records = q.all()
            for r in records:
                r.status = "paid"
            session.commit()
            return len(records)

    def delete_by_counterpart(self, chat_id: str, counterpart: str, direction: str | None = None) -> int:
        with self._session_factory() as session:
            q = session.query(LoanModel).filter(
                LoanModel.chat_id == chat_id,
                func.lower(LoanModel.counterpart) == counterpart.lower(),
            )
            if direction:
                q = q.filter(LoanModel.direction == direction)
            records = q.all()
            for r in records:
                session.delete(r)
            session.commit()
            return len(records)

    def find_by_chat(self, chat_id: str) -> list[Loan]:
        with self._session_factory() as session:
            records = (
                session.query(LoanModel)
                .filter_by(chat_id=chat_id)
                .order_by(LoanModel.created_at.desc())
                .all()
            )
            return [self._to_entity(r) for r in records]

    @staticmethod
    def _to_entity(r: LoanModel) -> Loan:
        return Loan(
            id=r.id,
            chat_id=r.chat_id,
            direction=LoanDirection(r.direction),
            counterpart=r.counterpart,
            amount=Decimal(str(r.amount)),
            description=r.description,
            status=LoanStatus(r.status),
            created_at=r.created_at,
        )
