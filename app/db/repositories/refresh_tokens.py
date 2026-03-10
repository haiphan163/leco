import uuid
from datetime import datetime

from app.db.errors import EntityDoesNotExist
from app.db.repositories.base import BaseRepository
from app.models.domain.refresh_tokens import RefreshToken


class RefreshTokenRepository(BaseRepository):
    def create_refresh_token(
        self, user_id: uuid.UUID, expires_at: datetime
    ) -> RefreshToken:
        token = str(uuid.uuid4())
        row = RefreshToken(token=token, user_id=user_id, expires_at=expires_at)
        self.session.add(row)
        self.session.commit()
        self.session.refresh(row)
        return row

    def get_by_token(self, token: str) -> RefreshToken:
        row = self.session.query(RefreshToken).filter_by(token=token).first()
        if row is None:
            raise EntityDoesNotExist("refresh token does not exist")
        return row

    def revoke(self, token_row: RefreshToken) -> None:
        token_row.revoked = True
        self.session.commit()
