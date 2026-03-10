from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from app.core.config import get_app_settings
from app.core.settings.app import AppSettings
from app.db.errors import EntityDoesNotExist
from app.db.repositories.users import UserRepository
from app.db.session import get_db
from app.models.domain.users import UserInDB
from app.services import jwt as jwt_service


def get_current_user(
    access_token: str = Cookie(default=None),
    db: Session = Depends(get_db),
    settings: AppSettings = Depends(get_app_settings),
) -> UserInDB:
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    try:
        username = jwt_service.get_username_from_token(
            token=access_token,
            secret_key=settings.secret_key.get_secret_value(),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    repo = UserRepository(session=db)
    try:
        return repo.get_user_by_username(username=username)
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
