"""
app/main.py

FastAPI application factory.

Responsibilities:
  - Configure logging before anything else
  - Run database initialisation on startup (via lifespan)
  - Register routers with correct version prefix
  - Install global exception handlers for clean error responses
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.config import get_settings
from app.database import init_db
from app.logger import setup_logging

# ── Bootstrap logging before the first log call ───────────────────────────────
setup_logging()

logger = logging.getLogger(__name__)
settings = get_settings()


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Async context manager that runs startup / shutdown logic.

    On startup:
      - Creates database tables if they do not already exist.

    On shutdown:
      - Any cleanup (e.g. closing connection pools) would go here.
    """
    logger.info("Application starting up | version=%s", settings.app_version)
    await init_db()
    yield
    logger.info("Application shutting down")


# ── Application instance ──────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """
    Construct and configure the FastAPI application.

    Separated into a factory function so tests can spin up their own instance
    without side effects on the global state.
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "An Address Book API.  "
            "Create, update, delete, and search addresses by geographic proximity."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    from app.api.v1.addresses import router as addresses_router

    app.include_router(addresses_router, prefix="/api/v1")

    # ── Global exception handlers ─────────────────────────────────────────────

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError
    ):
        errors = []

        for error in exc.errors():
            errors.append({
                "field": error["loc"][-1],
                "message": error["msg"]
            })

        return JSONResponse(
            status_code=422,
            content={
                "status": "error",
                "message": "Validation failed",
                "errors": errors
            }
        )
    

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        """Convert domain ValueErrors into 400 Bad Request responses."""
        logger.warning("ValueError | path=%s msg=%s", request.url.path, exc)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """
        Catch-all for unexpected errors.

        Returns 500 without leaking internal details to the client; the full
        traceback is written to the log so ops can diagnose the issue.
        """
        logger.exception("Unhandled exception | path=%s", request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred"},
        )

    # ── Health-check ──────────────────────────────────────────────────────────

    @app.get("/health", tags=["Health"], summary="Health check")
    async def health_check() -> dict:
        """Returns 200 OK when the application is running."""
        return {"status": "ok", "version": settings.app_version}

    return app


app = create_app()
