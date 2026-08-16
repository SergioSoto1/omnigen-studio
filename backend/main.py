"""
OmniGen AI — AI Generation Platform

FastAPI application entry point.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from database.engine import init_db

# Import providers package to trigger auto-registration
import services.providers  # noqa: F401

from routers import generate, history, providers, files
from workers.polling import start_polling_loop, stop_polling_loop

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown logic."""
    # Startup
    logger.info("🚀 Starting OmniGen AI Generation Platform")
    await init_db()
    logger.info("✅ Database initialized")

    # Start background polling worker
    polling_task = asyncio.create_task(start_polling_loop())
    logger.info("✅ Polling worker started")

    # Log registered providers
    from services.providers.registry import list_provider_names

    providers_list = list_provider_names()
    logger.info("✅ Registered providers: %s", ", ".join(providers_list))

    yield

    # Shutdown
    stop_polling_loop()
    polling_task.cancel()
    try:
        await polling_task
    except asyncio.CancelledError:
        pass
    logger.info("👋 OmniGen AI shut down cleanly")


# Create the FastAPI app
app = FastAPI(
    title="OmniGen AI — AI Generation Platform",
    description="Personal platform for AI image and video generation",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend on localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(generate.router)
app.include_router(history.router)
app.include_router(providers.router)
app.include_router(files.router)


# ── Global Error Handlers ────────────────────────────────────────

@app.exception_handler(KeyError)
async def key_error_handler(request: Request, exc: KeyError):
    """Handle provider not found errors."""
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception):
    """Catch-all error handler."""
    logger.error("Unhandled error: %s", exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# ── Health Check ─────────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    from services.providers.registry import list_provider_names

    return {
        "status": "healthy",
        "providers": list_provider_names(),
    }
