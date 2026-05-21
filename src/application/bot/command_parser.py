import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Optional


@dataclass
class RegisterExpenseCommand:
    amount: Decimal
    category: str
    description: str = ""


@dataclass
class ListExpensesCommand:
    category: Optional[str] = None
    period: Optional[str] = None  # "today" | "week" | "month" | None


@dataclass
class SummaryCommand:
    pass


@dataclass
class RegisterLoanCommand:
    direction: str  # "lent" | "borrowed"
    amount: Decimal
    counterpart: str
    description: str = ""


@dataclass
class ListLoansCommand:
    pass


@dataclass
class MarkLoanPaidCommand:
    counterpart: str
    direction: str | None = None  # "lent" | "borrowed" | None (ambos)


@dataclass
class DeleteLastExpenseCommand:
    pass


@dataclass
class DeleteExpenseByIndexCommand:
    index: int  # 1-based


@dataclass
class DeleteLoanCommand:
    counterpart: str
    direction: str | None = None  # "lent" | "borrowed" | None (ambos)


@dataclass
class SetBudgetCommand:
    category: str
    amount: Decimal


@dataclass
class ListBudgetsCommand:
    pass


@dataclass
class SocialCommand:
    kind: str  # "greeting" | "thanks" | "goodbye" | "acknowledge"


@dataclass
class GenerateInviteCommand:
    pass


@dataclass
class ListInvitesCommand:
    pass


@dataclass
class HelpCommand:
    pass


@dataclass
class UnknownCommand:
    text: str = ""


@dataclass
class ServiceErrorCommand:
    pass


Command = (
    RegisterExpenseCommand
    | ListExpensesCommand
    | SummaryCommand
    | RegisterLoanCommand
    | ListLoansCommand
    | MarkLoanPaidCommand
    | DeleteLoanCommand
    | DeleteLastExpenseCommand
    | DeleteExpenseByIndexCommand
    | SetBudgetCommand
    | ListBudgetsCommand
    | SocialCommand
    | GenerateInviteCommand
    | ListInvitesCommand
    | HelpCommand
    | UnknownCommand
    | ServiceErrorCommand
)


def parse_command(text: str) -> Command:
    t = text.strip()
    lower = t.lower()

    # gasto <monto> <categoría> [descripción]
    m = re.match(r'^gasto\s+(\d+(?:\.\d+)?)\s+(\S+)(?:\s+(.+))?$', lower)
    if m:
        try:
            return RegisterExpenseCommand(
                amount=Decimal(m.group(1)),
                category=m.group(2),
                description=m.group(3) or "",
            )
        except InvalidOperation:
            pass

    # resumen
    if lower in ("resumen", "resumen gastos"):
        return SummaryCommand()

    # gastos [categoría]
    m = re.match(r'^gastos(?:\s+(\S+))?$', lower)
    if m:
        return ListExpensesCommand(category=m.group(1))

    # preste <monto> a <persona> [descripción]
    m = re.match(r'^preste\s+(\d+(?:\.\d+)?)\s+a\s+(\S+)(?:\s+(.+))?$', lower)
    if m:
        try:
            return RegisterLoanCommand(
                direction="lent",
                amount=Decimal(m.group(1)),
                counterpart=m.group(2),
                description=m.group(3) or "",
            )
        except InvalidOperation:
            pass

    # me prestaron <monto> de <persona> [descripción]
    m = re.match(r'^me prestaron\s+(\d+(?:\.\d+)?)\s+de\s+(\S+)(?:\s+(.+))?$', lower)
    if m:
        try:
            return RegisterLoanCommand(
                direction="borrowed",
                amount=Decimal(m.group(1)),
                counterpart=m.group(2),
                description=m.group(3) or "",
            )
        except InvalidOperation:
            pass

    # prestamos
    if lower == "prestamos":
        return ListLoansCommand()

    # ayuda
    if lower in ("ayuda", "help", "?"):
        return HelpCommand()

    return UnknownCommand(text=t)
