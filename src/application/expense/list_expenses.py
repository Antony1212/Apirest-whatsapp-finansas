from decimal import Decimal
from typing import Optional
from src.domain.expense.entities import Expense
from src.domain.expense.ports import ExpenseRepository


class ListExpensesUseCase:
    def __init__(self, repository: ExpenseRepository) -> None:
        self._repo = repository

    def execute(self, chat_id: str, category: Optional[str] = None, period: Optional[str] = None) -> list[Expense]:
        return self._repo.find_by_chat(chat_id, category, period)

    def summary(self, chat_id: str, period: Optional[str] = None) -> dict[str, Decimal]:
        return self._repo.sum_by_category(chat_id, period)
