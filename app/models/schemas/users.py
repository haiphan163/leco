from typing import Optional

from pydantic import BaseModel, EmailStr


class UserInResponse(BaseModel):
    email: EmailStr
    username: str


class UserInLogin(BaseModel):
    email: EmailStr
    password: str


class UserInRegistered(UserInLogin):
    username: str


class UserInUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    bio: Optional[str] = None
