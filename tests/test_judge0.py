from unittest.mock import MagicMock, patch

import pytest
from judge0 import Status

from app.models.domain.submissions import Language, SubmissionStatus
from app.services.judge0 import (
    LANGUAGE_MAP,
    _map_status,
    submit_to_judge0,
)


class TestMapStatus:
    def test_accepted(self):
        assert _map_status(Status.ACCEPTED) == SubmissionStatus.ACCEPTED

    def test_wrong_answer(self):
        assert _map_status(Status.WRONG_ANSWER) == SubmissionStatus.WRONG_ANSWER

    def test_time_limit_exceeded(self):
        assert _map_status(Status.TIME_LIMIT_EXCEEDED) == SubmissionStatus.TIME_LIMIT_EXCEEDED

    def test_compile_error(self):
        assert _map_status(Status.COMPILATION_ERROR) == SubmissionStatus.COMPILE_ERROR

    def test_runtime_errors(self):
        runtime_statuses = [
            Status.RUNTIME_ERROR_SIGSEGV,
            Status.RUNTIME_ERROR_SIGXFSZ,
            Status.RUNTIME_ERROR_SIGFPE,
            Status.RUNTIME_ERROR_SIGABRT,
            Status.RUNTIME_ERROR_NZEC,
            Status.RUNTIME_ERROR_OTHER,
            Status.INTERNAL_ERROR,
            Status.EXEC_FORMAT_ERROR,
        ]
        for s in runtime_statuses:
            assert _map_status(s) == SubmissionStatus.RUNTIME_ERROR

    def test_unknown_status_defaults_to_runtime_error(self):
        assert _map_status(999) == SubmissionStatus.RUNTIME_ERROR


class TestLanguageMapping:
    def test_all_languages_mapped(self):
        for lang in Language:
            assert lang in LANGUAGE_MAP

    def test_python_maps_correctly(self):
        import judge0
        assert LANGUAGE_MAP[Language.PYTHON] == judge0.PYTHON

    def test_javascript_maps_correctly(self):
        import judge0
        assert LANGUAGE_MAP[Language.JAVASCRIPT] == judge0.JAVASCRIPT


def _make_result(status=Status.ACCEPTED, time=None, memory=None):
    result = MagicMock()
    result.status = status
    result.time = time
    result.memory = memory
    return result


class TestSubmitToJudge0:
    @patch("app.services.judge0.judge0")
    @patch("app.services.judge0.get_judge0_client")
    def test_all_tests_pass(self, mock_get_client, mock_judge0):
        mock_judge0.run.return_value = [
            _make_result(Status.ACCEPTED, time=0.01, memory=1024),
            _make_result(Status.ACCEPTED, time=0.02, memory=2048),
        ]

        test_cases = [
            {"input": "1 2", "expected_output": "3"},
            {"input": "3 4", "expected_output": "7"},
        ]

        result = submit_to_judge0("print(sum(map(int,input().split())))", Language.PYTHON, test_cases)

        assert result["status"] == SubmissionStatus.ACCEPTED
        assert result["time_ms"] == 30
        assert result["memory_kb"] == 2048

    @patch("app.services.judge0.judge0")
    @patch("app.services.judge0.get_judge0_client")
    def test_first_test_fails(self, mock_get_client, mock_judge0):
        mock_judge0.run.return_value = [
            _make_result(Status.WRONG_ANSWER, time=0.01, memory=1024),
            _make_result(Status.ACCEPTED, time=0.02, memory=2048),
        ]

        result = submit_to_judge0("print('wrong')", Language.PYTHON, [
            {"input": "1", "expected_output": "2"},
            {"input": "2", "expected_output": "3"},
        ])

        assert result["status"] == SubmissionStatus.WRONG_ANSWER

    @patch("app.services.judge0.judge0")
    @patch("app.services.judge0.get_judge0_client")
    def test_compile_error(self, mock_get_client, mock_judge0):
        mock_judge0.run.return_value = [
            _make_result(Status.COMPILATION_ERROR, time=None, memory=None),
        ]

        result = submit_to_judge0("invalid syntax {{{", Language.CPP, [
            {"input": "1", "expected_output": "1"},
        ])

        assert result["status"] == SubmissionStatus.COMPILE_ERROR
        assert result["time_ms"] is None
        assert result["memory_kb"] is None

    @patch("app.services.judge0.judge0")
    @patch("app.services.judge0.get_judge0_client")
    def test_submissions_created_correctly(self, mock_get_client, mock_judge0):
        mock_judge0.run.return_value = [
            _make_result(Status.ACCEPTED, time=0.1, memory=512),
        ]

        submit_to_judge0("code", Language.PYTHON, [{"input": "in", "expected_output": "out"}])

        mock_judge0.run.assert_called_once()
        call_kwargs = mock_judge0.run.call_args[1]
        assert call_kwargs["client"] == mock_get_client.return_value
        assert len(call_kwargs["submissions"]) == 1
