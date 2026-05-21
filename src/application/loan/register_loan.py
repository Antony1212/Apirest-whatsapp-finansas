from decimal import Decimal
from src.domain.loan.entities import Loan, LoanDirection
from src.domain.loan.ports import LoanRepository


class RegisterLoanUseCase:
    def __init__(self, repository: LoanRepository) -> None:
        self._repo = repository

    def execute(
        self,
        chat_id: str,
        direction: LoanDirection,
        counterpart: str,
        amount: Decimal,
        description: str,
    ) -> Loan:
        loan = Loan.create(chat_id, direction, counterpart, amount, description)
        self._repo.save(loan)
        return loan
