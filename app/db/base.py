from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.core.config import get_app_settings

settings = get_app_settings()

engine = create_engine(
    str(settings.database_url),
    pool_pre_ping=True,
    pool_size=settings.pool_size,
    max_overflow=settings.max_connection_count - settings.min_connection_count,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass
