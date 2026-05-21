import asyncio
import logging
from src.application.expense.list_expenses import ListExpensesUseCase
from src.application.bot import response_formatter as fmt
from src.infrastructure.database.models import UserModel
from src.infrastructure.repositories.postgres_expense import PostgresExpenseRepository

logger = logging.getLogger(__name__)


async def send_monthly_summaries(session_factory, sender, session_id: str, tz: str = "America/Lima") -> None:
    logger.info("Monthly summary job started")
    expense_repo = PostgresExpenseRepository(session_factory, tz=tz)

    with session_factory() as session:
        users = session.query(UserModel).all()

    for user in users:
        try:
            totals = await asyncio.to_thread(ListExpensesUseCase(expense_repo).summary, user.chat_id, "last_month")
            if not totals:
                continue
            text = "📅 *Resumen mensual de gastos:*\n\n" + fmt.format_summary(totals)
            await sender.send_text(session_id, user.chat_id, text)
            logger.info("Monthly summary sent to %s", user.chat_id)
        except Exception as exc:
            logger.error("Monthly summary failed for %s: %s", user.chat_id, exc)
