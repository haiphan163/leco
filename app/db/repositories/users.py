import uuid
from typing import Optional

from app.db.errors import EntityDoesNotExist
from app.db.repositories.base import BaseRepository
from app.models.domain.users import UserInDB


class UserRepository(BaseRepository):
    def get_user_by_email(self, email: str) -> UserInDB:
        user_row: UserInDB | None = (
            self.session.query(UserInDB).filter_by(email=email).first()
        )
        if user_row:
            return user_row
        raise EntityDoesNotExist("user with email {0} does not exist".format(email))

    def get_user_by_username(self, username: str) -> UserInDB:
        user_row: UserInDB | None = (
            self.session.query(UserInDB).filter_by(username=username).first()
        )
        if user_row:
            return user_row
        raise EntityDoesNotExist(
            "user with username {0} does not exist".format(username)
        )

    def get_user_by_id(self, user_id: uuid.UUID) -> UserInDB:
        user_row: UserInDB | None = (
            self.session.query(UserInDB).filter_by(id=user_id).first()
        )
        if user_row:
            return user_row
        raise EntityDoesNotExist(f"user with id {user_id} does not exist")

    def create_user(self, username: str, email: str, password: str) -> UserInDB:
        user = UserInDB(username=username, email=email)
        user.change_password(password=password)

        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        return user

    def update_user(
            self,
            user: UserInDB,
            username: Optional[str] = None,
            email: Optional[str] = None,
            password: Optional[str] = None,
            bio: Optional[str] = None,
    ) -> UserInDB:
        user = self.get_user_by_username(user.username)
        user.username = username or user.username
        user.email = email or user.email
        user.bio = bio or user.bio
        if password:
            user.change_password(password=password)

        self.session.commit()
        self.session.refresh(user)
        return user
