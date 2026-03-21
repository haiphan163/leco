import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel

from app.models.domain.problems import DifficultyLevel


class ExampleItem(BaseModel):
    input: str
    output: str
    explanation: Optional[str] = None


class TestCaseItem(BaseModel):
    input: str
    expected_output: str


class ProblemInCreate(BaseModel):
    title: str
    description: str
    difficulty: DifficultyLevel
    tags: List[str] = []
    examples: List[ExampleItem] = []
    constraints: str = ""
    test_cases: List[TestCaseItem] = []


class ProblemInUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    difficulty: Optional[DifficultyLevel] = None
    tags: Optional[List[str]] = None
    examples: Optional[List[ExampleItem]] = None
    constraints: Optional[str] = None
    test_cases: Optional[List[TestCaseItem]] = None


class ProblemInResponse(BaseModel):
    id: uuid.UUID
    title: str
    slug: str
    description: str
    difficulty: DifficultyLevel
    tags: List[str]
    examples: List[Any]
    constraints: str
    total_submitted: int
    total_accepted: int
    acceptance_rate: float
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProblemListResponse(BaseModel):
    problems: List[ProblemInResponse]
    total: int
    limit: int
    offset: int
