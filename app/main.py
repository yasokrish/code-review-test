from contextlib import asynccontextmanager
import threading
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.github.exceptions import GitHubError
from app.models.config import get_settings
from app.ollama.exceptions import OllamaError
from app.utils.logging import get_logger, setup_logging

logger = get_logger(__name__)


def _warmup_ollama_background() -> None:
    def run() -> None:
        try:
            from app.api.dependencies import get_ollama_client

            get_ollama_client().warmup()
        except Exception as exc:
            logger.warning("Ollama warmup skipped: %s", exc)

    threading.Thread(target=run, daemon=True, name="ollama-warmup").start()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    if settings.ollama_timeout_seconds < 300:
        logger.warning(
            "OLLAMA_TIMEOUT_SECONDS=%d is low for CPU inference; set >= 600 in .env",
            settings.ollama_timeout_seconds,
        )
    if settings.has_github_env_config():
        logger.info(
            "Starting AI Code Review Bot for %s/%s (model: %s)",
            settings.github_owner,
            settings.github_repository,
            settings.ollama_model,
        )
    else:
        logger.info(
            "Starting AI Code Review Bot without env GitHub config (model: %s)",
            settings.ollama_model,
        )
    _warmup_ollama_background()
    yield
    logger.info("Shutting down AI Code Review Bot")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AI Code Review Bot",
        description="Privacy-first GitHub PR reviews using local Ollama/Mistral",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    @app.exception_handler(GitHubError)
    async def github_error_handler(request: Request, exc: GitHubError) -> JSONResponse:
        status = exc.status_code or 502
        return JSONResponse(status_code=status, content={"detail": str(exc)})

    @app.exception_handler(OllamaError)
    async def ollama_error_handler(request: Request, exc: OllamaError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    return app


app = create_app()
