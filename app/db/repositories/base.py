from sqlalchemy.orm import Session


class BaseRepository:
    def __init__(self, session: Session):
        self._session = session

    @property
    def session(self) -> Session:
        return self._session
