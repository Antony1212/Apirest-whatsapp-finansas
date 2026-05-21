import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def cleanup_expired_states(session_factory) -> None:
    from src.infrastructure.database.models import BotStateModel
    with session_factory() as session:
        deleted = (
            session.query(BotStateModel)
            .filter(BotStateModel.expires_at < datetime.now(timezone.utc))
            .delete()
        )
        session.commit()
    if deleted:
        logger.info("Cleaned up %d expired bot states", deleted)
