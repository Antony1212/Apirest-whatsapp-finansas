import asyncio
import logging
import time
from collections import defaultdict, deque
from decimal import Decimal
from src.application.bot.nlp_parser import parse_with_nlp, detect_admin_command
from src.application.bot.command_parser import (
    RegisterExpenseCommand, ListExpensesCommand, SummaryCommand,
    RegisterLoanCommand, ListLoansCommand, MarkLoanPaidCommand, DeleteLoanCommand,
    DeleteLastExpenseCommand, DeleteExpenseByIndexCommand, SetBudgetCommand, ListBudgetsCommand,
    GenerateInviteCommand, ListInvitesCommand,
    SocialCommand, HelpCommand, UnknownCommand, ServiceErrorCommand,
)
from src.application.bot import response_formatter as fmt
from src.application.expense.register_expense import RegisterExpenseUseCase
from src.application.expense.list_expenses import ListExpensesUseCase
from src.application.expense.delete_last_expense import DeleteLastExpenseUseCase
from src.application.loan.register_loan import RegisterLoanUseCase
from src.application.loan.list_loans import ListLoansUseCase
from src.application.loan.mark_loan_paid import MarkLoanPaidUseCase
from src.domain.loan.entities import LoanDirection
from src.domain.message.entities import IncomingMessage
from src.domain.message.ports import MessageSender
from src.domain.expense.ports import ExpenseRepository
from src.domain.loan.ports import LoanRepository
from src.infrastructure.repositories.postgres_user import PostgresUserRepository
from src.infrastructure.repositories.postgres_budget import PostgresBudgetRepository
from src.infrastructure.repositories.postgres_bot_state import PostgresBotStateRepository
from src.infrastructure.repositories.postgres_invite import PostgresInviteRepository

logger = logging.getLogger(__name__)

LARGE_AMOUNT_THRESHOLD = 200
RATE_LIMIT_MAX = 10     # mensajes máximos
RATE_LIMIT_WINDOW = 60  # en segundos


class BotHandler:
    def __init__(
        self,
        sender: MessageSender,
        expense_repo: ExpenseRepository,
        loan_repo: LoanRepository,
        groq_api_key: str = "",
        user_repo: PostgresUserRepository | None = None,
        access_pin: str = "",
        budget_repo: PostgresBudgetRepository | None = None,
        state_repo: PostgresBotStateRepository | None = None,
        invite_repo: PostgresInviteRepository | None = None,
        admin_phone: str = "",
    ) -> None:
        self._sender = sender
        self._expense_repo = expense_repo
        self._loan_repo = loan_repo
        self._groq_api_key = groq_api_key
        self._user_repo = user_repo
        self._access_pin = access_pin
        self._budget_repo = budget_repo
        self._state_repo = state_repo
        self._invite_repo = invite_repo
        self._admin_phone = admin_phone

        # Rate limiting
        self._msg_timestamps: dict[str, deque] = defaultdict(deque)

        # Cache en memoria — fuente de verdad en runtime
        self._pending_auth: set[str] = set()
        self._pending_phones: dict[str, str] = {}
        self._pending_confirmations: dict[str, RegisterExpenseCommand] = {}
        self._last_expense_list: dict[str, list] = {}

    def load_states(self) -> None:
        """Carga estados persistidos al iniciar. Solo se llama una vez."""
        if not self._state_repo:
            return
        all_states = self._state_repo.load_all()

        for chat_id, data in all_states.get("pending_auth", {}).items():
            self._pending_auth.add(chat_id)
            self._pending_phones[chat_id] = data.get("phone", "")

        for chat_id, data in all_states.get("pending_confirmation", {}).items():
            try:
                self._pending_confirmations[chat_id] = RegisterExpenseCommand(
                    amount=Decimal(str(data["amount"])),
                    category=data["category"],
                    description=data.get("description", ""),
                )
            except Exception:
                pass

        for chat_id, items in all_states.get("last_expense_list", {}).items():
            self._last_expense_list[chat_id] = items  # lista de dicts, se usa solo el .id

        logger.info("States loaded | auth=%d | confirmations=%d | lists=%d",
                    len(self._pending_auth), len(self._pending_confirmations), len(self._last_expense_list))

    def _persist(self, state_type: str, chat_id: str, data: dict | None) -> None:
        if not self._state_repo:
            return
        try:
            if data is None:
                self._state_repo.delete(chat_id, state_type)
            else:
                self._state_repo.save(chat_id, state_type, data)
        except Exception as exc:
            logger.warning("State persist failed | %s | %s: %s", state_type, chat_id, exc)

    def _is_rate_limited(self, chat_id: str) -> bool:
        now = time.monotonic()
        dq = self._msg_timestamps[chat_id]
        while dq and now - dq[0] > RATE_LIMIT_WINDOW:
            dq.popleft()
        dq.append(now)
        return len(dq) > RATE_LIMIT_MAX

    async def handle(self, message: IncomingMessage) -> None:
        if message.from_me or message.type != "chat":
            return

        if self._is_rate_limited(message.chat_id):
            logger.warning("Rate limit hit | chat=%s", message.chat_id)
            return

        is_admin = bool(self._admin_phone and message.sender_phone == self._admin_phone)

        # 1. Comandos de admin (solo si el mensaje viene del admin)
        if is_admin:
            admin_cmd = detect_admin_command(message.body)
            if admin_cmd is not None:
                response = await asyncio.to_thread(self._process_admin, admin_cmd)
                await self._sender.send_text(message.session_id, message.chat_id, response)
                return

        # 2. Verificación de código de invitación pendiente
        if message.chat_id in self._pending_auth:
            response = await asyncio.to_thread(self._resolve_auth, message.chat_id, message.body)
            await self._sender.send_text(message.session_id, message.chat_id, response)
            return

        # 3. Usuario nuevo
        if self._user_repo and await asyncio.to_thread(self._user_repo.is_new, message.chat_id):
            # El admin no necesita código de invitación
            if is_admin:
                await asyncio.to_thread(self._user_repo.register, message.chat_id, message.sender_phone)
                response = fmt.format_welcome()
            elif self._invite_repo:
                self._pending_auth.add(message.chat_id)
                self._pending_phones[message.chat_id] = message.sender_phone
                self._persist("pending_auth", message.chat_id, {"phone": message.sender_phone})
                response = fmt.format_invite_request()
            else:
                await asyncio.to_thread(self._user_repo.register, message.chat_id, message.sender_phone)
                response = fmt.format_welcome()
            await self._sender.send_text(message.session_id, message.chat_id, response)
            return

        # 4. Confirmación de gasto grande pendiente
        if message.chat_id in self._pending_confirmations:
            response = await asyncio.to_thread(self._resolve_confirmation, message.chat_id, message.body)
            await self._sender.send_text(message.session_id, message.chat_id, response)
            return

        # 5. Flujo normal
        command = await parse_with_nlp(message.body, self._groq_api_key)
        logger.info("Command | chat=%s | type=%s", message.chat_id, type(command).__name__)

        response = await asyncio.to_thread(self._process, message.chat_id, command)
        await self._sender.send_text(message.session_id, message.chat_id, response)

    def _resolve_auth(self, chat_id: str, body: str) -> str:
        if self._invite_repo and self._invite_repo.validate_and_use(body.strip(), chat_id):
            self._pending_auth.discard(chat_id)
            phone = self._pending_phones.pop(chat_id, "")
            self._user_repo.register(chat_id, phone)
            self._persist("pending_auth", chat_id, None)
            return fmt.format_welcome()
        return fmt.format_invite_error()

    def _process_admin(self, command) -> str:
        if isinstance(command, GenerateInviteCommand):
            if not self._invite_repo:
                return "⚙️ Sistema de invitaciones no disponible."
            code = self._invite_repo.generate(self._admin_phone)
            return fmt.format_invite_generated(code)
        if isinstance(command, ListInvitesCommand):
            if not self._invite_repo:
                return "⚙️ Sistema de invitaciones no disponible."
            codes = self._invite_repo.list_all(self._admin_phone)
            return fmt.format_invites_list(codes)
        return fmt.format_unknown()

    def _resolve_confirmation(self, chat_id: str, body: str) -> str:
        pending = self._pending_confirmations.pop(chat_id)
        self._persist("pending_confirmation", chat_id, None)
        if body.strip().lower() in ("sí", "si", "s", "yes", "confirmar", "ok", "dale"):
            expense = RegisterExpenseUseCase(self._expense_repo).execute(
                chat_id, pending.amount, pending.category, pending.description
            )
            return fmt.format_expense_registered(expense)
        return "❌ Gasto cancelado."

    def _check_budget(self, chat_id: str, category: str) -> str | None:
        limit = self._budget_repo.get_budget(chat_id, category)
        if not limit:
            return None
        totals = ListExpensesUseCase(self._expense_repo).summary(chat_id, period="month")
        spent = totals.get(category, 0)
        pct = int(spent / limit * 100)
        if spent >= limit:
            return f"🚨 *Presupuesto de {category.capitalize()} excedido:* S/{spent:.2f} / S/{limit:.2f}"
        if pct >= 80:
            return f"⚠️ Llevas el {pct}% de tu presupuesto en {category.capitalize()}: S/{spent:.2f} / S/{limit:.2f}"
        return None

    def _process(self, chat_id: str, command) -> str:
        if isinstance(command, RegisterExpenseCommand):
            if command.amount >= LARGE_AMOUNT_THRESHOLD:
                self._pending_confirmations[chat_id] = command
                self._persist("pending_confirmation", chat_id, {
                    "amount": str(command.amount),
                    "category": command.category,
                    "description": command.description,
                })
                return fmt.format_large_amount_confirmation(command.amount, command.category)
            expense = RegisterExpenseUseCase(self._expense_repo).execute(
                chat_id, command.amount, command.category, command.description
            )
            response = fmt.format_expense_registered(expense)
            if self._budget_repo:
                warning = self._check_budget(chat_id, command.category)
                if warning:
                    response += f"\n\n{warning}"
            return response

        if isinstance(command, ListExpensesCommand):
            expenses = ListExpensesUseCase(self._expense_repo).execute(chat_id, command.category, command.period)
            self._last_expense_list[chat_id] = expenses
            self._persist("last_expense_list", chat_id, [
                {"id": e.id, "amount": str(e.amount), "category": e.category, "description": e.description}
                for e in expenses
            ])
            return fmt.format_expenses_list(expenses, command.category, command.period)

        if isinstance(command, SummaryCommand):
            totals = ListExpensesUseCase(self._expense_repo).summary(chat_id)
            return fmt.format_summary(totals)

        if isinstance(command, RegisterLoanCommand):
            direction = LoanDirection.LENT if command.direction == "lent" else LoanDirection.BORROWED
            loan = RegisterLoanUseCase(self._loan_repo).execute(
                chat_id, direction, command.counterpart, command.amount, command.description
            )
            return fmt.format_loan_registered(loan)

        if isinstance(command, ListLoansCommand):
            loans = ListLoansUseCase(self._loan_repo).execute(chat_id)
            return fmt.format_loans_list(loans)

        if isinstance(command, MarkLoanPaidCommand):
            count = MarkLoanPaidUseCase(self._loan_repo).execute(chat_id, command.counterpart, command.direction)
            return fmt.format_loan_paid(command.counterpart, count)

        if isinstance(command, DeleteLoanCommand):
            count = self._loan_repo.delete_by_counterpart(chat_id, command.counterpart, command.direction)
            return fmt.format_loan_deleted(command.counterpart, count)

        if isinstance(command, DeleteLastExpenseCommand):
            expense = DeleteLastExpenseUseCase(self._expense_repo).execute(chat_id)
            return fmt.format_expense_deleted(expense)

        if isinstance(command, DeleteExpenseByIndexCommand):
            last_list = self._last_expense_list.get(chat_id, [])
            idx = command.index - 1
            if not last_list:
                return "📋 Primero escribe *gastos* para ver la lista y luego borra por número."
            if idx < 0 or idx >= len(last_list):
                return f"❌ Número inválido. La lista tiene {len(last_list)} gasto(s)."
            item = last_list[idx]
            expense_id = item.id if hasattr(item, "id") else item["id"]
            expense = self._expense_repo.delete_by_id(expense_id)
            if expense is None:
                return f"❌ No se pudo eliminar el gasto número {command.index}."
            self._last_expense_list[chat_id].pop(idx)
            self._persist("last_expense_list", chat_id, [
                {"id": e.id if hasattr(e, "id") else e["id"],
                 "amount": str(e.amount if hasattr(e, "amount") else e["amount"]),
                 "category": e.category if hasattr(e, "category") else e["category"],
                 "description": e.description if hasattr(e, "description") else e["description"]}
                for e in self._last_expense_list[chat_id]
            ])
            return fmt.format_expense_deleted(expense)

        if isinstance(command, SocialCommand):
            return fmt.format_social(command.kind)

        if isinstance(command, HelpCommand):
            return fmt.format_help()

        if isinstance(command, SetBudgetCommand):
            if self._budget_repo:
                self._budget_repo.set_budget(chat_id, command.category, command.amount)
            return fmt.format_budget_set(command.category, command.amount)

        if isinstance(command, ListBudgetsCommand):
            budgets = self._budget_repo.get_all(chat_id) if self._budget_repo else {}
            spent = ListExpensesUseCase(self._expense_repo).summary(chat_id)
            return fmt.format_budgets_list(budgets, spent)

        if isinstance(command, ServiceErrorCommand):
            return fmt.format_service_error()

        if isinstance(command, UnknownCommand) and command.text == "[blocked]":
            return fmt.format_blocked()

        return fmt.format_unknown()
