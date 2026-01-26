from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from starlette import status
from starlette.status import HTTP_201_CREATED

from app.core.config import get_app_settings
from app.core.settings.app import AppSettings
from app.db.errors import EntityDoesNotExist
from app.db.repositories.users import UserRepository
from app.db.session import get_db
from app.models.schemas.users import UserInLogin, UserInResponse, UserInRegistered
from app.resources import constants
from app.services import jwt
from app.services.authentication import check_email_is_taken, check_username_is_taken

router = APIRouter()


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(session=db)


@router.post("/login", response_model=UserInResponse, name="auth:login")
async def login(
        response: Response,
        user_login: UserInLogin = Body(..., embed=True, alias="user"),
        users_repo: UserRepository = Depends(get_user_repository),
        settings: AppSettings = Depends(get_app_settings),
):
    wrong_login_error = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=constants.INCORRECT_LOGIN_INPUT,
    )

    try:
        user = users_repo.get_user_by_email(str(user_login.email))
    except EntityDoesNotExist:
        raise wrong_login_error

    if not user.check_password(password=user_login.password):
        raise wrong_login_error

    access_token = jwt.create_access_token_for_user(
        user=user,
        secret_key=settings.secret_key.get_secret_value(),
    )

    # 🔐 Set JWT as HttpOnly cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=not settings.debug,  # True in production (HTTPS)
        samesite="lax",  # or "strict" / "none" (for cross-site)
        max_age=60 * 60 * 24,  # 1 day
        path="/",
    )

    return UserInResponse(
        username=user_login.username,
        email=user_login.email,
    )


@router.post(
    "",
    status_code=HTTP_201_CREATED,
    response_model=UserInResponse,
    name="auth:register",
)
async def register(
        response: Response,
        user_register: UserInRegistered = Body(..., embed=True, alias="user"),
        users_repo: UserRepository = Depends(get_user_repository),
        settings: AppSettings = Depends(get_app_settings),
):
    if check_email_is_taken(repo=users_repo, email=str(user_register.email)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=constants.EMAIL_TAKEN,
        )

    if check_username_is_taken(repo=users_repo, username=str(user_register.username)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=constants.USER_NAME_TAKEN,
        )

    user = users_repo.create_user(
        username=user_register.username,
        email=str(user_register.email),
        password=user_register.password,
    )

    access_token = jwt.create_access_token_for_user(
        user=user,
        secret_key=settings.secret_key.get_secret_value(),
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=not settings.debug,  # True in production (HTTPS)
        samesite="lax",  # or "strict" / "none" (for cross-site)
        max_age=60 * 60 * 24,  # 1 day
        path="/",
    )

    return UserInResponse(
        username=user_register.username,
        email=user_register.email,
    )
