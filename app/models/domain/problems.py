import enum

from sqlalchemy import Enum as SAEnum, Float, JSON, String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain.base import BaseModel


class DifficultyLevel(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Problem(BaseModel):
    __tablename__ = "problems"

    title: Mapped[str] = mapped_column(String, unique=True, index=True)
    slug: Mapped[str] = mapped_column(String, unique=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[DifficultyLevel] = mapped_column(
        SAEnum(DifficultyLevel, name="difficultylevel"), nullable=False
    )
    tags: Mapped[list] = mapped_column(JSON, default=list)
    examples: Mapped[list] = mapped_column(JSON, default=list)
    constraints: Mapped[str] = mapped_column(String, default="")
    test_cases: Mapped[list] = mapped_column(JSON, default=list)
    total_submitted: Mapped[int] = mapped_column(Integer, default=0)
    total_accepted: Mapped[int] = mapped_column(Integer, default=0)
    acceptance_rate: Mapped[float] = mapped_column(Float, default=0)
