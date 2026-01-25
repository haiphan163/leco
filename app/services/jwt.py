from datetime import datetime, timedelta, timezone
from typing import Dict

import jwt
from jwt.exceptions import DecodeError, ExpiredSignatureError, InvalidTokenError
from pydantic import ValidationError

from app.models.domain.users import UserInDB
from app.models.schemas.jwt import JWTMeta, JWTUser

JWT_SUBJECT = "access"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # one week


def create_jwt_token(
        *,
        jwt_content: Dict[str, str],
        secret_key: str,
        expires_delta: timedelta,
) -> str:
    to_encode = jwt_content.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update(JWTMeta(exp=expire, sub=JWT_SUBJECT).model_dump())
    return jwt.encode(to_encode, secret_key, algorithm=ALGORITHM)


def create_access_token_for_user(user: UserInDB, secret_key: str) -> str:
    return create_jwt_token(
        jwt_content=JWTUser(username=user.username).model_dump(),
        secret_key=secret_key,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def get_username_from_token(token: str, secret_key: str) -> str:
    try:
        payload = jwt.decode(token, secret_key, algorithms=[ALGORITHM])
        return JWTUser(**payload).username
    except ExpiredSignatureError:
        raise ValueError("token has expired")
    except (DecodeError, InvalidTokenError) as decode_error:
        raise ValueError("unable to decode JWT token") from decode_error
    except ValidationError as validation_error:
        raise ValueError("malformed payload in token") from validation_error
