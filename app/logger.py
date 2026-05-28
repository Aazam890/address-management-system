"""
app/logger.py

Centralised logging configuration for the application.

Call `setup_logging()` exactly once during application startup.  Every other
module should obtain its own logger via `logging.getLogger(__name__)` – this
ensures log records carry the correct module path for easy filtering.
"""

import logging
import sys
from typing import Optional


def setup_logging(level: Optional[str] = None) -> None:
    """
    Configure the root logger with a consistent format.

    Args:
        level: Optional override for the log level (e.g. ``"DEBUG"``).
               Defaults to the value in application settings.
    """
    from app.config import get_settings

    settings = get_settings()
    log_level_str = (level or settings.log_level).upper()
    log_level = getattr(logging, log_level_str, logging.INFO)

    # ── Formatter ─────────────────────────────────────────────────────────────
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Handler – stdout (structured, human-readable) ─────────────────────────
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # ── Root logger ───────────────────────────────────────────────────────────
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid adding duplicate handlers if setup_logging() is called more than once
    if not root_logger.handlers:
        root_logger.addHandler(handler)

    # Silence noisy third-party loggers in production
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.DEBUG if settings.debug else logging.WARNING
    )

    logging.getLogger(__name__).info(
        "Logging configured | level=%s", log_level_str
    )
