from abc import ABC, abstractmethod
from src.domain.loan.entities import Loan


class LoanRepository(ABC):
    @abstractmethod
    def save(self, loan: Loan) -> None: ...

    @abstractmethod
    def find_by_chat(self, chat_id: str) -> list[Loan]: ...

    @abstractmethod
    def mark_paid(self, chat_id: str, counterpart: str, direction: str | None = None) -> int: ...

    @abstractmethod
    def delete_by_counterpart(self, chat_id: str, counterpart: str, direction: str | None = None) -> int: ...
