import logging
import uvicorn
from src.shared.config import get_settings
from src.infrastructure.http.server import create_app

app = create_app()

if __name__ == "__main__":
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=False)
