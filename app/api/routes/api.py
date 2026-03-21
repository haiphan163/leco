from fastapi import APIRouter

from app.api.routes import authentication, healthcheck, problems, submissions

api_router = APIRouter()
api_router.include_router(
    healthcheck.router, tags=["healthcheck"], prefix="/healthcheck"
)
api_router.include_router(
    authentication.router, tags=["authentication"], prefix="/authentication"
)
api_router.include_router(
    problems.router, tags=["problems"], prefix="/problems"
)
api_router.include_router(
    submissions.router, tags=["submissions"], prefix="/submissions"
)
