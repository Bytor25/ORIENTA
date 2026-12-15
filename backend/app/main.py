from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.config.settings import get_settings
from app.core.exceptions import AppBaseException
from app.core.observability import init_sentry

settings = get_settings()
init_sentry(settings)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Al arrancar: revisa las descargas interrumpidas y limpia los archivos vencidos cada 10 minutos."""
    stop = None
    url = settings.database_url.get_secret_value()
    if url:
        from app.api.deps import _engine_for
        from app.downloads.factory import build_download_service, start_maintenance

        stop = start_maintenance(build_download_service(_engine_for(url), settings))
    yield
    if stop:
        stop.set()


app = FastAPI(
    lifespan=lifespan,
    title=settings.app_name,
    version="1.0.0",
    description="Normalized environmental station data API",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "healthy", "provider": settings.data_provider}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Invalid request", "errors": exc.errors()},
    )


@app.exception_handler(AppBaseException)
async def app_exception_handler(request: Request, exc: AppBaseException) -> JSONResponse:
    content: dict = {"detail": exc.message}
    if exc.details:
        content["errors"] = exc.details
    headers = (
        {"Retry-After": str(exc.retry_after_seconds)}
        if hasattr(exc, "retry_after_seconds")
        else None
    )
    return JSONResponse(status_code=exc.status_code, content=content, headers=headers)
