import logging
import os
from logging.handlers import RotatingFileHandler
from app.core.config import ROOT


def setup_logging(service):
    root = logging.getLogger()
    if any(getattr(h, "rag_service", None) == service for h in root.handlers):
        return
    folder = ROOT / os.getenv("LOG_DIR", "logs")
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        folder / f"{service}.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    handler.rag_service = service
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    handler.setFormatter(fmt)
    root.addHandler(handler)
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)
    root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    for name in ("httpx", "httpcore", "opensearch", "urllib3", "uvicorn.access"):
        logging.getLogger(name).setLevel(logging.WARNING)
    logging.getLogger(__name__).info("Logging initialized service=%s", service)
