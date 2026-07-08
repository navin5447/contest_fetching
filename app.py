from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from models import ErrorResponse, HealthResponse
from routers.contest import router as contest_router
from services.contest_service import ContestService
from utils import BackendError, ContestNotFoundError, InvalidContestSlugError, LeetCodeRequestError, build_logger

logger = build_logger(__name__)

app = FastAPI(title=settings.app_name, version=settings.version)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(contest_router)
app.state.settings = settings
app.state.contest_service = ContestService.create(settings)


@app.exception_handler(ContestNotFoundError)
def contest_not_found_handler(_: Request, exc: ContestNotFoundError) -> JSONResponse:
    """Return a JSON 404 response for missing contests."""

    logger.error("Error: %s", exc)
    return JSONResponse(status_code=404, content=ErrorResponse(message="Contest not found").model_dump())


@app.exception_handler(InvalidContestSlugError)
def invalid_slug_handler(_: Request, exc: InvalidContestSlugError) -> JSONResponse:
    """Return a JSON 400 response for invalid slugs."""

    logger.error("Error: %s", exc)
    return JSONResponse(status_code=400, content=ErrorResponse(message=str(exc)).model_dump())


@app.exception_handler(BackendError)
def backend_error_handler(_: Request, exc: BackendError) -> JSONResponse:
    """Return a JSON 500 response for backend failures."""

    logger.exception("Error: %s", exc)
    message = "Unable to fetch latest contest from LeetCode." if isinstance(exc, LeetCodeRequestError) else "Internal server error"
    return JSONResponse(status_code=500, content=ErrorResponse(message=message).model_dump())


@app.exception_handler(RequestValidationError)
def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Return a JSON 400 response for validation errors."""

    logger.error("Error: %s", exc)
    return JSONResponse(status_code=400, content=ErrorResponse(message="Invalid request").model_dump())


@app.exception_handler(Exception)
def unexpected_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Return a safe JSON 500 response for unexpected failures."""

    logger.exception("Unexpected error: %s", exc)
    return JSONResponse(status_code=500, content=ErrorResponse(message="Internal server error").model_dump())


@app.get("/")
def root() -> dict[str, str]:
    """Return a lightweight service banner."""

    return {"status": "ok", "service": settings.app_name, "version": settings.version}


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return a basic health response."""

    return HealthResponse()
