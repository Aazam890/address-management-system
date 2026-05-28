"""
app/database.py

Async SQLAlchemy engine and session factory.

All database I/O in this project is async (via aiosqlite) so that FastAPI can
process other requests while waiting on DB round-trips.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# ── Engine ────────────────────────────────────────────────────────────────────
# echo=True will log every SQL statement when DEBUG mode is on – very handy
# during development, but should remain False in production.
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
    # SQLite-specific: allow the connection to be used across threads
    connect_args={"check_same_thread": False},
)

# ── Session factory ───────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # keep loaded attrs accessible after commit
    autoflush=False,
    autocommit=False,
)


# ── Declarative base ──────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    """Shared declarative base – all ORM models inherit from this."""
    pass


# ── Helpers ───────────────────────────────────────────────────────────────────

async def init_db() -> None:
    """
    Create all tables defined in ORM models.

    Called once at application startup via the FastAPI lifespan handler so
    the database is ready before the first request arrives.
    """
    # Import models here to ensure they are registered on Base.metadata
    from app.models import address  # noqa: F401

    logger.info("Initialising database – creating tables if they do not exist")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialisation complete")


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that yields an async DB session for a single request.

    The session is automatically committed on success or rolled back on any
    exception, and always closed when the request finishes.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
