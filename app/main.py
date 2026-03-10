from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from starlette.middleware.cors import CORSMiddleware

from app.api.errors.http_error import http_error_handler
from app.api.errors.validation_error import http422_error_handler
from app.api.routes.api import api_router
from app.core.config import get_app_settings
from app.db.base import Base, engine
from app.models.domain.users import UserInDB  # noqa: F401 - registers model
from app.models.domain.problems import Problem  # noqa: F401 - registers model
from app.models.domain.refresh_tokens import RefreshToken  # noqa: F401 - registers model


def get_application() -> FastAPI:
    settings = get_app_settings()

    application = FastAPI(**settings.fastapi_kwargs)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_hosts,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.api_prefix)

    application.add_exception_handler(HTTPException, http_error_handler)
    application.add_exception_handler(RequestValidationError, http422_error_handler)

    return application


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


application = get_application()

@application.on_event("startup")
async def startup_event():
    init_db()
