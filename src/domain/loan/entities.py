import uuid
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime, UTC
from enum import Enum


class LoanDirection(str, Enum):
    LENT = "lent"
    BORROWED = "borrowed"


class LoanStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"


@dataclass(frozen=True)
class Loan:
    id: str
    chat_id: str
    direction: LoanDirection
    counterpart: str
    amount: Decimal
    description: str
    status: LoanStatus
    created_at: datetime

    @staticmethod
    def create(
        chat_id: str,
        direction: LoanDirection,
        counterpart: str,
        amount: Decimal,
        description: str,
    ) -> "Loan":
        return Loan(
            id=str(uuid.uuid4()),
            chat_id=chat_id,
            direction=direction,
            counterpart=counterpart.lower().strip(),
            amount=amount,
            description=description.strip(),
            status=LoanStatus.PENDING,
            created_at=datetime.now(UTC),
        )
