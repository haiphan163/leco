import logging
import uuid

from app.db.repositories.problems import ProblemRepository
from app.db.repositories.submissions import SubmissionRepository
from app.models.domain.submissions import Language
from app.services.judge0 import submit_to_judge0

logger = logging.getLogger(__name__)


def execute_submission(
    submission_id: uuid.UUID,
    problem_id: uuid.UUID,
    code: str,
    language: Language,
    db_session_factory,
) -> None:
    session = db_session_factory()
    try:
        problem_repo = ProblemRepository(session=session)
        problem = problem_repo.get_problem_by_id(problem_id)

        if not problem.test_cases:
            logger.warning(
                "Problem '%s' has no test cases, skipping execution for submission '%s'",
                problem.slug,
                submission_id,
            )
            return

        result = submit_to_judge0(code, language, problem.test_cases)

        submissions_repo = SubmissionRepository(session=session)
        submissions_repo.update_submission_status(
            submission_id=submission_id,
            status=result["status"],
            runtime_ms=result.get("time_ms"),
            memory_kb=result.get("memory_kb"),
        )
    except Exception:
        logger.exception("Failed to execute submission '%s'", submission_id)
    finally:
        session.close()
