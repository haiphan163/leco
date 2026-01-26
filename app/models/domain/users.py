from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain.base import BaseModel
from app.services import security


class UserInDB(BaseModel):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String, unique=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    bio: Mapped[str] = mapped_column(String, default="")
    salt: Mapped[str] = mapped_column(String, default="")
    hashed_password: Mapped[str] = mapped_column(String, default="")

    def check_password(self, password: str) -> bool:
        return security.verify_password(self.salt + password, self.hashed_password)

    def change_password(self, password: str) -> None:
        salt = security.generate_salt()
        self.salt = salt
        self.hashed_password = security.get_password_hash(salt + password)
