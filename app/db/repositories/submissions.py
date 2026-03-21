import uuid
from typing import List, Optional

from app.db.errors import EntityDoesNotExist, NotAuthorized
from app.db.repositories.base import BaseRepository
from app.models.domain.problems import Problem
from app.models.domain.submissions import Language, Submission, SubmissionStatus


class SubmissionRepository(BaseRepository):
    def create_submission(
        self,
        user_id: uuid.UUID,
        problem_slug: str,
        code: str,
        language: Language,
    ) -> Submission:
        problem = self.session.query(Problem).filter_by(slug=problem_slug).first()
        if not problem:
            raise EntityDoesNotExist(f"problem with slug '{problem_slug}' does not exist")

        submission = Submission(
            user_id=user_id,
            problem_id=problem.id,
            code=code,
            language=language,
            status=SubmissionStatus.PENDING,
        )
        self.session.add(submission)
        problem.total_submitted += 1
        self.session.commit()
        self.session.refresh(submission)
        return submission

    def get_submission_by_id(
        self, submission_id: uuid.UUID, requesting_user_id: uuid.UUID
    ) -> Submission:
        submission = self.session.query(Submission).filter_by(id=submission_id).first()
        if not submission:
            raise EntityDoesNotExist(f"submission with id '{submission_id}' does not exist")
        if submission.user_id != requesting_user_id:
            raise NotAuthorized("you do not have access to this submission")
        return submission

    def get_submissions_by_user(
        self, user_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> tuple[List[Submission], int]:
        query = self.session.query(Submission).filter(Submission.user_id == user_id)
        total = query.count()
        submissions = (
            query.order_by(Submission.created_at.desc()).offset(offset).limit(limit).all()
        )
        return submissions, total

    def get_submissions_by_user_and_problem(
        self,
        user_id: uuid.UUID,
        problem_slug: str,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[List[Submission], int]:
        query = (
            self.session.query(Submission)
            .join(Problem, Submission.problem_id == Problem.id)
            .filter(Problem.slug == problem_slug, Submission.user_id == user_id)
        )
        total = query.count()
        submissions = (
            query.order_by(Submission.created_at.desc()).offset(offset).limit(limit).all()
        )
        return submissions, total

    def update_submission_status(
        self,
        submission_id: uuid.UUID,
        status: SubmissionStatus,
        runtime_ms: Optional[int] = None,
        memory_kb: Optional[int] = None,
    ) -> Submission:
        submission = self.session.query(Submission).filter_by(id=submission_id).first()
        if not submission:
            raise EntityDoesNotExist(f"submission with id '{submission_id}' does not exist")

        submission.status = status
        if runtime_ms is not None:
            submission.runtime_ms = runtime_ms
        if memory_kb is not None:
            submission.memory_kb = memory_kb

        if status == SubmissionStatus.ACCEPTED:
            problem = self.session.query(Problem).filter_by(id=submission.problem_id).first()
            if problem:
                problem.total_accepted += 1
                if problem.total_submitted > 0:
                    problem.acceptance_rate = problem.total_accepted / problem.total_submitted * 100

        self.session.commit()
        self.session.refresh(submission)
        return submission
