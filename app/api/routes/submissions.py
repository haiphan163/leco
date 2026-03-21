import uuid
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from app.api.dependencies import get_current_user
from app.db.errors import EntityDoesNotExist, NotAuthorized
from app.db.repositories.submissions import SubmissionRepository
from app.db.session import get_db
from app.models.domain.users import UserInDB
from app.models.schemas.submissions import (
    SubmissionInCreate,
    SubmissionInResponse,
    SubmissionListResponse,
)

router = APIRouter()


def get_submission_repository(db: Session = Depends(get_db)) -> SubmissionRepository:
    return SubmissionRepository(session=db)


@router.post(
    "",
    response_model=SubmissionInResponse,
    status_code=status.HTTP_201_CREATED,
    name="submissions:create",
)
async def create_submission(
    submission_in: SubmissionInCreate = Body(..., embed=True, alias="submission"),
    submissions_repo: SubmissionRepository = Depends(get_submission_repository),
    current_user: UserInDB = Depends(get_current_user),
):
    try:
        submission = submissions_repo.create_submission(
            user_id=current_user.id,
            problem_slug=submission_in.problem_slug,
            code=submission_in.code,
            language=submission_in.language,
        )
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{submission_in.problem_slug}' not found",
        )
    return SubmissionInResponse.model_validate(submission)


@router.get(
    "/{submission_id}",
    response_model=SubmissionInResponse,
    name="submissions:get",
)
async def get_submission(
    submission_id: uuid.UUID,
    submissions_repo: SubmissionRepository = Depends(get_submission_repository),
    current_user: UserInDB = Depends(get_current_user),
):
    try:
        submission = submissions_repo.get_submission_by_id(
            submission_id=submission_id,
            requesting_user_id=current_user.id,
        )
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Submission '{submission_id}' not found",
        )
    except NotAuthorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this submission",
        )
    return SubmissionInResponse.model_validate(submission)


@router.get(
    "",
    response_model=SubmissionListResponse,
    name="submissions:list",
)
async def list_submissions(
    limit: int = 20,
    offset: int = 0,
    problem_slug: Optional[str] = None,
    submissions_repo: SubmissionRepository = Depends(get_submission_repository),
    current_user: UserInDB = Depends(get_current_user),
):
    if problem_slug:
        submissions, total = submissions_repo.get_submissions_by_user_and_problem(
            user_id=current_user.id,
            problem_slug=problem_slug,
            limit=limit,
            offset=offset,
        )
    else:
        submissions, total = submissions_repo.get_submissions_by_user(
            user_id=current_user.id,
            limit=limit,
            offset=offset,
        )
    return SubmissionListResponse(
        submissions=[SubmissionInResponse.model_validate(s) for s in submissions],
        total=total,
        limit=limit,
        offset=offset,
    )
