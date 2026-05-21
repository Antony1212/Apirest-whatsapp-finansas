import asyncio
import logging
from contextlib import asynccontextmanager
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from src.infrastructure.http.routes.webhook import router as webhook_router
from src.infrastructure.openwa.client import OpenWAClient
from src.infrastructure.database.engine import build_engine, build_session_factory, Base
from src.infrastructure.database import models  # noqa: F401
from src.infrastructure.repositories.postgres_expense import PostgresExpenseRepository
from src.infrastructure.repositories.postgres_loan import PostgresLoanRepository
from src.infrastructure.repositories.postgres_user import PostgresUserRepository
from src.infrastructure.repositories.postgres_message import PostgresMessageRepository
from src.infrastructure.repositories.postgres_budget import PostgresBudgetRepository
from src.infrastructure.repositories.postgres_bot_state import PostgresBotStateRepository
from src.infrastructure.repositories.postgres_invite import PostgresInviteRepository
from src.infrastructure.scheduler.monthly_summary import send_monthly_summaries
from src.infrastructure.scheduler.cleanup_states import cleanup_expired_states
from src.application.bot.bot_handler import BotHandler
from src.shared.config import get_settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    engine = build_engine(settings.database_url)
    await asyncio.to_thread(Base.metadata.create_all, engine)
    logger.info("Database tables ready")

    session_factory = build_session_factory(engine)
    sender = OpenWAClient(settings)

    app.state.message_repo = PostgresMessageRepository(session_factory)
    state_repo = PostgresBotStateRepository(session_factory)
    invite_repo = PostgresInviteRepository(session_factory)
    bot_handler = BotHandler(
        sender=sender,
        expense_repo=PostgresExpenseRepository(session_factory, tz=settings.timezone),
        loan_repo=PostgresLoanRepository(session_factory),
        groq_api_key=settings.groq_api_key,
        user_repo=PostgresUserRepository(session_factory),
        access_pin=settings.access_pin,
        budget_repo=PostgresBudgetRepository(session_factory),
        state_repo=state_repo,
        invite_repo=invite_repo,
        admin_phone=settings.admin_phone,
    )
    await asyncio.to_thread(bot_handler.load_states)
    app.state.bot_handler = bot_handler

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        send_monthly_summaries,
        trigger="cron",
        day=1, hour=8, minute=0,
        kwargs={
            "session_factory": session_factory,
            "sender": sender,
            "session_id": settings.openwa_session_id,
            "tz": settings.timezone,
        },
    )
    scheduler.add_job(
        cleanup_expired_states,
        trigger="interval",
        hours=6,
        kwargs={"session_factory": session_factory},
    )
    scheduler.start()
    logger.info("Scheduler started — monthly summary every 1st at 08:00")

    if not settings.openwa_api_key:
        logger.warning("OPENWA_API_KEY not set — webhook endpoint is PUBLIC, anyone can send messages")

    yield

    scheduler.shutdown(wait=False)
    await asyncio.to_thread(engine.dispose)


def create_app() -> FastAPI:
    app = FastAPI(
        title="WhatsApp Bot — Gastos y Préstamos",
        version="0.3.0",
        lifespan=lifespan,
    )
    app.include_router(webhook_router)
    return app
