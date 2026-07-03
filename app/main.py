from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.github.exceptions import GitHubError
from app.models.config import get_settings
from app.ollama.exceptions import OllamaError
from app.utils.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    logger.info(
        "Starting AI Code Review Bot for %s/%s (model: %s)",
        settings.github_owner,
        settings.github_repository,
        settings.ollama_model,
    )
    yield
    logger.info("Shutting down AI Code Review Bot")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Code Review Bot",
        description="Privacy-first GitHub PR reviews using local Ollama/Mistral",
        version="1.0.0",
        lifespan=lifespan,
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
