from fastapi import APIRouter

from app.api.routes import healthcheck, authentication

api_router = APIRouter()
api_router.include_router(
    healthcheck.router, tags=["healthcheck"], prefix="/healthcheck"
)
api_router.include_router(
    authentication.router, tags=["authentication"], prefix="/authentication"
)
