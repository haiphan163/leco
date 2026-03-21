import logging
from functools import lru_cache
from typing import Any, Dict, List

import judge0
from judge0 import Client, Status, Submission

from app.core.config import get_app_settings
from app.models.domain.submissions import Language, SubmissionStatus

logger = logging.getLogger(__name__)

LANGUAGE_MAP: Dict[str, judge0.LanguageAlias] = {
    Language.PYTHON: judge0.PYTHON,
    Language.JAVASCRIPT: judge0.JAVASCRIPT,
    Language.JAVA: judge0.JAVA,
    Language.CPP: judge0.CPP,
    Language.GO: judge0.GO,
    Language.RUST: judge0.RUST,
}

_STATUS_MAP: Dict[int, SubmissionStatus] = {
    Status.ACCEPTED: SubmissionStatus.ACCEPTED,
    Status.WRONG_ANSWER: SubmissionStatus.WRONG_ANSWER,
    Status.TIME_LIMIT_EXCEEDED: SubmissionStatus.TIME_LIMIT_EXCEEDED,
    Status.COMPILATION_ERROR: SubmissionStatus.COMPILE_ERROR,
    Status.RUNTIME_ERROR_SIGSEGV: SubmissionStatus.RUNTIME_ERROR,
    Status.RUNTIME_ERROR_SIGXFSZ: SubmissionStatus.RUNTIME_ERROR,
    Status.RUNTIME_ERROR_SIGFPE: SubmissionStatus.RUNTIME_ERROR,
    Status.RUNTIME_ERROR_SIGABRT: SubmissionStatus.RUNTIME_ERROR,
    Status.RUNTIME_ERROR_NZEC: SubmissionStatus.RUNTIME_ERROR,
    Status.RUNTIME_ERROR_OTHER: SubmissionStatus.RUNTIME_ERROR,
    Status.INTERNAL_ERROR: SubmissionStatus.RUNTIME_ERROR,
    Status.EXEC_FORMAT_ERROR: SubmissionStatus.RUNTIME_ERROR,
}


def _map_status(status: Status) -> SubmissionStatus:
    return _STATUS_MAP.get(status, SubmissionStatus.RUNTIME_ERROR)


@lru_cache(maxsize=1)
def get_judge0_client() -> Client:
    settings = get_app_settings()
    return Client(endpoint=settings.judge0_url)


def submit_to_judge0(
    code: str,
    language: Language,
    test_cases: List[Dict[str, str]],
) -> Dict[str, Any]:
    client = get_judge0_client()

    submissions = [
        Submission(
            source_code=code,
            language=LANGUAGE_MAP[language],
            stdin=tc["input"],
            expected_output=tc["expected_output"],
        )
        for tc in test_cases
    ]

    results = judge0.run(client=client, submissions=submissions)

    # Aggregate: if any test case fails, report the first failure
    total_time_ms = 0
    max_memory_kb = 0
    final_status = SubmissionStatus.ACCEPTED

    for result in results:
        if result.time:
            total_time_ms += int(float(result.time) * 1000)
        if result.memory:
            max_memory_kb = max(max_memory_kb, int(result.memory))

        if result.status != Status.ACCEPTED:
            final_status = _map_status(result.status)
            break

    return {
        "status": final_status,
        "time_ms": total_time_ms if total_time_ms > 0 else None,
        "memory_kb": max_memory_kb if max_memory_kb > 0 else None,
    }
