from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Body, Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from starlette import status
from starlette.status import HTTP_201_CREATED

from app.core.config import get_app_settings
from app.core.settings.app import AppSettings
from app.db.errors import EntityDoesNotExist
from app.db.repositories.refresh_tokens import RefreshTokenRepository
from app.db.repositories.users import UserRepository
from app.db.session import get_db
from app.models.schemas.users import UserInLogin, UserInResponse, UserInRegistered
from app.resources import constants
from app.services import jwt
from app.services.authentication import check_email_is_taken, check_username_is_taken

router = APIRouter()

REFRESH_TOKEN_EXPIRE_DAYS = 7
REFRESH_TOKEN_MAX_AGE = 60 * 60 * 24 * REFRESH_TOKEN_EXPIRE_DAYS
ACCESS_TOKEN_MAX_AGE = 60 * 15  # 15 minutes


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(session=db)


def get_refresh_token_repository(db: Session = Depends(get_db)) -> RefreshTokenRepository:
    return RefreshTokenRepository(session=db)


def _set_access_cookie(response: Response, token: str, debug: bool) -> None:
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=not debug,
        samesite="lax",
        max_age=ACCESS_TOKEN_MAX_AGE,
        path="/",
    )


def _set_refresh_cookie(response: Response, token: str, debug: bool) -> None:
    response.set_cookie(
        key="refresh_token",
        value=token,
        httponly=True,
        secure=not debug,
        samesite="lax",
        max_age=REFRESH_TOKEN_MAX_AGE,
        path="/",
    )


@router.post("/login", response_model=UserInResponse, name="auth:login")
async def login(
    response: Response,
    user_login: UserInLogin = Body(..., embed=True, alias="user"),
    users_repo: UserRepository = Depends(get_user_repository),
    refresh_tokens_repo: RefreshTokenRepository = Depends(get_refresh_token_repository),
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
    _set_access_cookie(response, access_token, settings.debug)

    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    rt = refresh_tokens_repo.create_refresh_token(user_id=user.id, expires_at=expires_at)
    _set_refresh_cookie(response, rt.token, settings.debug)

    return UserInResponse(username=user.username, email=user.email)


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
    refresh_tokens_repo: RefreshTokenRepository = Depends(get_refresh_token_repository),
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
    _set_access_cookie(response, access_token, settings.debug)

    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    rt = refresh_tokens_repo.create_refresh_token(user_id=user.id, expires_at=expires_at)
    _set_refresh_cookie(response, rt.token, settings.debug)

    return UserInResponse(username=user_register.username, email=user_register.email)


@router.post("/refresh", response_model=UserInResponse, name="auth:refresh")
async def refresh(
    response: Response,
    refresh_token: str = Cookie(default=None),
    users_repo: UserRepository = Depends(get_user_repository),
    refresh_tokens_repo: RefreshTokenRepository = Depends(get_refresh_token_repository),
    settings: AppSettings = Depends(get_app_settings),
):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    try:
        token_row = refresh_tokens_repo.get_by_token(refresh_token)
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=constants.REFRESH_TOKEN_NOT_FOUND,
        )

    if token_row.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=constants.REFRESH_TOKEN_REVOKED,
        )

    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=constants.REFRESH_TOKEN_EXPIRED,
        )

    try:
        user = users_repo.get_user_by_id(token_row.user_id)
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # Rotate: revoke old, issue new
    refresh_tokens_repo.revoke(token_row)
    expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    new_rt = refresh_tokens_repo.create_refresh_token(user_id=user.id, expires_at=expires_at)

    access_token = jwt.create_access_token_for_user(
        user=user,
        secret_key=settings.secret_key.get_secret_value(),
    )
    _set_access_cookie(response, access_token, settings.debug)
    _set_refresh_cookie(response, new_rt.token, settings.debug)

    return UserInResponse(username=user.username, email=user.email)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, name="auth:logout")
async def logout(
    response: Response,
    refresh_token: str = Cookie(default=None),
    refresh_tokens_repo: RefreshTokenRepository = Depends(get_refresh_token_repository),
):
    if refresh_token:
        try:
            token_row = refresh_tokens_repo.get_by_token(refresh_token)
            refresh_tokens_repo.revoke(token_row)
        except EntityDoesNotExist:
            pass  # idempotent — token already gone

    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
