import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.models.domain.submissions import Language, SubmissionStatus


class SubmissionInCreate(BaseModel):
    problem_slug: str
    code: str
    language: Language


class SubmissionInResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    problem_id: uuid.UUID
    code: str
    language: Language
    status: SubmissionStatus
    runtime_ms: Optional[int] = None
    memory_kb: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SubmissionListResponse(BaseModel):
    submissions: List[SubmissionInResponse]
    total: int
    limit: int
    offset: int
