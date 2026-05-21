from src.domain.loan.ports import LoanRepository


class MarkLoanPaidUseCase:
    def __init__(self, loan_repo: LoanRepository) -> None:
        self._loan_repo = loan_repo

    def execute(self, chat_id: str, counterpart: str, direction: str | None = None) -> int:
        return self._loan_repo.mark_paid(chat_id, counterpart, direction)
