from decimal import Decimal
from src.domain.expense.entities import Expense
from src.domain.expense.ports import ExpenseRepository


class RegisterExpenseUseCase:
    def __init__(self, repository: ExpenseRepository) -> None:
        self._repo = repository

    def execute(self, chat_id: str, amount: Decimal, category: str, description: str) -> Expense:
        expense = Expense.create(chat_id, amount, category, description)
        self._repo.save(expense)
        return expense
