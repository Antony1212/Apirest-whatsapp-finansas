from src.domain.loan.entities import Loan
from src.domain.loan.ports import LoanRepository


class ListLoansUseCase:
    def __init__(self, repository: LoanRepository) -> None:
        self._repo = repository

    def execute(self, chat_id: str) -> list[Loan]:
        return self._repo.find_by_chat(chat_id)
