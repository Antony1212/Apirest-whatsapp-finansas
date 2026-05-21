from src.domain.expense.entities import Expense
from src.domain.expense.ports import ExpenseRepository


class DeleteLastExpenseUseCase:
    def __init__(self, expense_repo: ExpenseRepository) -> None:
        self._expense_repo = expense_repo

    def execute(self, chat_id: str) -> Expense | None:
        return self._expense_repo.delete_last(chat_id)
