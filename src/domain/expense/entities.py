import uuid
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime, UTC


@dataclass(frozen=True)
class Expense:
    id: str
    chat_id: str
    amount: Decimal
    category: str
    description: str
    created_at: datetime

    @staticmethod
    def create(chat_id: str, amount: Decimal, category: str, description: str) -> "Expense":
        return Expense(
            id=str(uuid.uuid4()),
            chat_id=chat_id,
            amount=amount,
            category=category.lower().strip(),
            description=description.strip(),
            created_at=datetime.now(UTC),
        )
