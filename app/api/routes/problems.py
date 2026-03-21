from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from app.api.dependencies import get_current_user
from app.db.errors import EntityDoesNotExist
from app.db.repositories.problems import ProblemRepository
from app.db.session import get_db
from app.models.domain.problems import DifficultyLevel
from app.models.domain.users import UserInDB
from app.models.schemas.problems import (
    ProblemInCreate,
    ProblemInResponse,
    ProblemInUpdate,
    ProblemListResponse,
)

router = APIRouter()


def get_problem_repository(db: Session = Depends(get_db)) -> ProblemRepository:
    return ProblemRepository(session=db)


@router.get("", response_model=ProblemListResponse, name="problems:list")
async def list_problems(
    limit: int = 20,
    offset: int = 0,
    difficulty: Optional[DifficultyLevel] = None,
    tag: Optional[str] = None,
    problems_repo: ProblemRepository = Depends(get_problem_repository),
):
    problems, total = problems_repo.get_problems(
        limit=limit, offset=offset, difficulty=difficulty, tag=tag
    )
    return ProblemListResponse(
        problems=[ProblemInResponse.model_validate(p) for p in problems],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{slug}", response_model=ProblemInResponse, name="problems:get")
async def get_problem(
    slug: str,
    problems_repo: ProblemRepository = Depends(get_problem_repository),
):
    try:
        problem = problems_repo.get_problem_by_slug(slug)
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{slug}' not found",
        )
    return ProblemInResponse.model_validate(problem)


@router.post(
    "",
    response_model=ProblemInResponse,
    status_code=status.HTTP_201_CREATED,
    name="problems:create",
)
async def create_problem(
    problem_in: ProblemInCreate = Body(..., embed=True, alias="problem"),
    problems_repo: ProblemRepository = Depends(get_problem_repository),
    _: UserInDB = Depends(get_current_user),
):
    problem = problems_repo.create_problem(
        title=problem_in.title,
        description=problem_in.description,
        difficulty=problem_in.difficulty,
        tags=problem_in.tags,
        examples=[e.model_dump() for e in problem_in.examples],
        constraints=problem_in.constraints,
        test_cases=[tc.model_dump() for tc in problem_in.test_cases],
    )
    return ProblemInResponse.model_validate(problem)


@router.put("/{slug}", response_model=ProblemInResponse, name="problems:update")
async def update_problem(
    slug: str,
    problem_in: ProblemInUpdate = Body(..., embed=True, alias="problem"),
    problems_repo: ProblemRepository = Depends(get_problem_repository),
    _: UserInDB = Depends(get_current_user),
):
    try:
        examples = (
            [e.model_dump() for e in problem_in.examples]
            if problem_in.examples is not None
            else None
        )
        test_cases = (
            [tc.model_dump() for tc in problem_in.test_cases]
            if problem_in.test_cases is not None
            else None
        )
        problem = problems_repo.update_problem(
            slug=slug,
            title=problem_in.title,
            description=problem_in.description,
            difficulty=problem_in.difficulty,
            tags=problem_in.tags,
            examples=examples,
            constraints=problem_in.constraints,
            test_cases=test_cases,
        )
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{slug}' not found",
        )
    return ProblemInResponse.model_validate(problem)


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT, name="problems:delete")
async def delete_problem(
    slug: str,
    problems_repo: ProblemRepository = Depends(get_problem_repository),
    _: UserInDB = Depends(get_current_user),
):
    try:
        problems_repo.delete_problem(slug)
    except EntityDoesNotExist:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Problem '{slug}' not found",
        )
