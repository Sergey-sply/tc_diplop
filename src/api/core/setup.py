from contextlib import asynccontextmanager

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.staticfiles import StaticFiles

from src.api.v1.endpoints.admin_tc import admin_router
from src.api.v1.endpoints.auth import auth_router
from src.api.v1.endpoints.content import admin_content_router, notifications_router, public_content_router
from src.api.v1.endpoints.client import client_router
from src.api.v1.endpoints.courses import courses_router
from src.api.v1.endpoints.trainer import trainer_router
from src.infrastructure.core.logger import get_logger
from src.infrastructure.core.settings import settings
from src.infrastructure.di.setup import init_di
from src.infrastructure.taskiq.broker import source, broker, scheduler

log = get_logger(__name__)


async def unhandled_exception_handler(request: Request, exc: Exception):
    log.error(
        "Unhandled exception",
        exc_info=exc,
        extra={"path": request.url.path, "method": request.method},
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@asynccontextmanager
async def lifespan(app: FastAPI):
    await source.startup()
    if not broker.is_worker_process:
        await scheduler.startup()

    yield

    await source.shutdown()
    if not broker.is_worker_process:
        await scheduler.shutdown()


def register_routes(app: FastAPI):
    api_router = APIRouter(prefix="/api")
    api_router.include_router(auth_router)
    api_router.include_router(courses_router)
    api_router.include_router(public_content_router)
    api_router.include_router(notifications_router)
    api_router.include_router(client_router)
    api_router.include_router(trainer_router)
    api_router.include_router(admin_router)
    api_router.include_router(admin_content_router)
    app.include_router(api_router)


def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(Exception, unhandled_exception_handler)


def create_fastapi_app() -> FastAPI:
    app = FastAPI(
        title="Training Center API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    init_di(app)
    register_routes(app)
    register_exception_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/media", StaticFiles(directory=settings.static_path), name="media")
    return app
