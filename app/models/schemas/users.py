from typing import Optional

from pydantic import BaseModel, EmailStr


class UserInLogin(BaseModel):
    email: str
    password: str


class UserInRegistered(UserInLogin):
    username: str


class UserInUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    bio: Optional[str] = None


class UserWithToken(BaseModel):
    token: str


class UserInResponse(BaseModel):
    user: UserWithToken
