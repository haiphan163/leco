import re
import uuid
from typing import List, Optional

from app.db.errors import EntityDoesNotExist
from app.db.repositories.base import BaseRepository
from app.models.domain.problems import DifficultyLevel, Problem


def _slugify(title: str) -> str:
    slug = title.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug


class ProblemRepository(BaseRepository):
    def get_problem_by_id(self, problem_id: uuid.UUID) -> Problem:
        problem = self.session.query(Problem).filter_by(id=problem_id).first()
        if problem:
            return problem
        raise EntityDoesNotExist(f"problem with id '{problem_id}' does not exist")

    def get_problem_by_slug(self, slug: str) -> Problem:
        problem = self.session.query(Problem).filter_by(slug=slug).first()
        if problem:
            return problem
        raise EntityDoesNotExist(f"problem with slug '{slug}' does not exist")

    def get_problems(
        self,
        limit: int = 20,
        offset: int = 0,
        difficulty: Optional[DifficultyLevel] = None,
        tag: Optional[str] = None,
    ) -> tuple[List[Problem], int]:
        query = self.session.query(Problem)
        if difficulty:
            query = query.filter(Problem.difficulty == difficulty)
        if tag:
            from sqlalchemy import cast, String

            query = query.filter(cast(Problem.tags, String).like(f'%"{tag}"%'))
        total = query.count()
        problems = (
            query.order_by(Problem.created_at.asc()).offset(offset).limit(limit).all()
        )
        return problems, total

    def create_problem(
        self,
        title: str,
        description: str,
        difficulty: DifficultyLevel,
        tags: list,
        examples: list,
        constraints: str,
        test_cases: list = None,
    ) -> Problem:
        slug = _slugify(title)
        if self.session.query(Problem).filter_by(slug=slug).first():
            count = self.session.query(Problem).count()
            slug = f"{slug}-{count + 1}"

        problem = Problem(
            title=title,
            slug=slug,
            description=description,
            difficulty=difficulty,
            tags=tags,
            examples=examples,
            constraints=constraints,
            test_cases=test_cases or [],
        )
        self.session.add(problem)
        self.session.commit()
        self.session.refresh(problem)
        return problem

    def update_problem(
        self,
        slug: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        difficulty: Optional[DifficultyLevel] = None,
        tags: Optional[list] = None,
        examples: Optional[list] = None,
        constraints: Optional[str] = None,
        test_cases: Optional[list] = None,
    ) -> Problem:
        problem = self.get_problem_by_slug(slug)
        if title is not None:
            problem.title = title
            problem.slug = _slugify(title)
        if description is not None:
            problem.description = description
        if difficulty is not None:
            problem.difficulty = difficulty
        if tags is not None:
            problem.tags = tags
        if examples is not None:
            problem.examples = examples
        if constraints is not None:
            problem.constraints = constraints
        if test_cases is not None:
            problem.test_cases = test_cases
        self.session.commit()
        self.session.refresh(problem)
        return problem

    def delete_problem(self, slug: str) -> None:
        problem = self.get_problem_by_slug(slug)
        self.session.delete(problem)
        self.session.commit()
