from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional
from src.domain.expense.entities import Expense


class ExpenseRepository(ABC):
    @abstractmethod
    def save(self, expense: Expense) -> None: ...

    @abstractmethod
    def find_by_chat(self, chat_id: str, category: Optional[str] = None, period: Optional[str] = None) -> list[Expense]: ...

    @abstractmethod
    def sum_by_category(self, chat_id: str, period: Optional[str] = None) -> dict[str, Decimal]: ...

    @abstractmethod
    def delete_last(self, chat_id: str) -> "Expense | None": ...

    @abstractmethod
    def delete_by_id(self, expense_id: str) -> "Expense | None": ...
