"""MoodSense AI FastAPI application."""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.database import init_db
from app.routes import analysis, analytics, auth, history, pages, profile
from app.utils.logging_config import configure_logging

settings = get_settings()
configure_logging()
logger = logging.getLogger("moodsense")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    logger.info("Database initialised at %s", settings.db_url)
    from app.ai.emotion_model import ModelNotReady, get_engine

    try:
        get_engine().load()
        logger.info("AI engine ready: backend=%s model=%s", get_engine().backend, get_engine().model_name)
    except ModelNotReady as exc:
        logger.error("AI engine failed to load at startup: %s", exc)
    yield


app = FastAPI(
    title="MoodSense AI – Intelligent Emotion Analysis Platform",
    version=settings.app_version,
    description=(
        "NLP-based emotion analysis with real transformer inference, JWT auth, "
        "persistent SQLite history and database-backed analytics."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    if request.url.path.startswith("/api"):
        logger.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, response.status_code, ms)
    response.headers["X-Process-Time-Ms"] = f"{ms:.1f}"
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        clean = {k: v for k, v in err.items() if k != "ctx"}
        if "ctx" in err:
            clean["ctx"] = {k: str(v) for k, v in err["ctx"].items()}
        errors.append(clean)
    first = errors[0] if errors else {}
    message = first.get("msg", "Invalid request.")
    return JSONResponse(status_code=422, content={"detail": message, "errors": errors})


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error. Please try again."})


app.mount("/static", StaticFiles(directory=settings.frontend_dir), name="static")

for module in (auth, analysis, history, analytics, profile, pages):
    app.include_router(module.router)


@app.get("/api/health", tags=["system"])
def health():
    from app.ai.emotion_model import get_engine

    engine = get_engine()
    return {
        "status": "ok" if engine.ready else "degraded",
        "database": "connected",
        "ai_backend": engine.backend,
        "ai_model": engine.model_name,
        "ai_ready": engine.ready,
    }
