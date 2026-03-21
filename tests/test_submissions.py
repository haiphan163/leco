import uuid

import pytest

SUBMISSIONS_URL = "/api/submissions"
PROBLEMS_URL = "/api/problems"


@pytest.fixture
def created_problem(auth_client, sample_problem_payload):
    resp = auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
    assert resp.status_code == 201
    return resp.json()


class TestCreateSubmission:
    def test_create_success(self, auth_client, created_problem, sample_submission_payload):
        resp = auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert data["language"] == "python"
        assert data["code"] == "def twoSum(nums, target): pass"
        assert "id" in data
        assert "user_id" in data
        assert "problem_id" in data

    def test_create_requires_auth(self, client, sample_submission_payload):
        resp = client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        assert resp.status_code == 401

    def test_create_problem_not_found(self, auth_client):
        payload = {
            "submission": {
                "problem_slug": "nonexistent-problem",
                "code": "print('hello')",
                "language": "python",
            }
        }
        resp = auth_client.post(SUBMISSIONS_URL, json=payload)
        assert resp.status_code == 404

    def test_create_invalid_language(self, auth_client, created_problem):
        payload = {
            "submission": {
                "problem_slug": "two-sum",
                "code": "print('hello')",
                "language": "cobol",
            }
        }
        resp = auth_client.post(SUBMISSIONS_URL, json=payload)
        assert resp.status_code == 422

    def test_create_increments_total_submitted(
        self, auth_client, created_problem, sample_submission_payload
    ):
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)

        problem_resp = auth_client.get(f"{PROBLEMS_URL}/two-sum")
        assert problem_resp.status_code == 200
        assert problem_resp.json()["total_submitted"] == 2


class TestGetSubmission:
    def test_get_own_submission(self, auth_client, created_problem, sample_submission_payload):
        create_resp = auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        assert create_resp.status_code == 201
        submission_id = create_resp.json()["id"]

        resp = auth_client.get(f"{SUBMISSIONS_URL}/{submission_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == submission_id
        assert data["status"] == "pending"
        assert "code" in data
        assert "language" in data
        assert "created_at" in data
        assert "updated_at" in data

    def test_get_submission_not_found(self, auth_client):
        random_id = str(uuid.uuid4())
        resp = auth_client.get(f"{SUBMISSIONS_URL}/{random_id}")
        assert resp.status_code == 404

    def test_get_submission_of_another_user(
        self, client, created_problem, sample_submission_payload, auth_client
    ):
        # User A (auth_client) creates a submission
        create_resp = auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        assert create_resp.status_code == 201
        submission_id = create_resp.json()["id"]

        # Register and log in as user B
        client.post(
            "/api/authentication",
            json={"user": {"username": "userb", "email": "userb@example.com", "password": "pass1234"}},
        )
        client.post(
            "/api/authentication/login",
            json={"user": {"email": "userb@example.com", "password": "pass1234"}},
        )

        # User B tries to access user A's submission
        resp = client.get(f"{SUBMISSIONS_URL}/{submission_id}")
        assert resp.status_code == 403

    def test_get_requires_auth(self, client, created_problem, sample_submission_payload, auth_client):
        create_resp = auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        submission_id = create_resp.json()["id"]

        # Use a fresh unauthenticated client
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        from app.main import application
        from app.db.session import get_db

        def override_get_db():
            from tests.conftest import SQLITE_URL
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker
            from sqlalchemy.pool import StaticPool
            engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
            TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            yield TestingSession()

        with patch("app.main.init_db"):
            with TestClient(application, cookies={}) as unauthenticated:
                unauthenticated.cookies.clear()
                resp = unauthenticated.get(f"{SUBMISSIONS_URL}/{submission_id}")
                assert resp.status_code == 401


class TestListSubmissions:
    def test_list_empty(self, auth_client):
        resp = auth_client.get(SUBMISSIONS_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["submissions"] == []

    def test_list_own_submissions(self, auth_client, created_problem, sample_submission_payload):
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)

        resp = auth_client.get(SUBMISSIONS_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 3
        assert len(data["submissions"]) == 3

    def test_list_pagination(self, auth_client, created_problem, sample_submission_payload):
        for _ in range(5):
            auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)

        resp = auth_client.get(f"{SUBMISSIONS_URL}?limit=2&offset=0")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 5
        assert len(data["submissions"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0

    def test_list_filter_by_problem_slug(self, auth_client, sample_submission_payload):
        # Create two different problems
        auth_client.post(
            PROBLEMS_URL,
            json={
                "problem": {
                    "title": "Two Sum",
                    "description": "Find two numbers that add up to target.",
                    "difficulty": "easy",
                }
            },
        )
        auth_client.post(
            PROBLEMS_URL,
            json={
                "problem": {
                    "title": "Three Sum",
                    "description": "Find three numbers that add up to zero.",
                    "difficulty": "medium",
                }
            },
        )

        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)
        auth_client.post(
            SUBMISSIONS_URL,
            json={"submission": {"problem_slug": "three-sum", "code": "pass", "language": "python"}},
        )

        resp = auth_client.get(f"{SUBMISSIONS_URL}?problem_slug=two-sum")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["submissions"][0]["code"] == "def twoSum(nums, target): pass"

    def test_list_only_returns_own_submissions(
        self, client, created_problem, sample_submission_payload, auth_client
    ):
        # User A creates a submission
        auth_client.post(SUBMISSIONS_URL, json=sample_submission_payload)

        # Register and log in as user B
        client.post(
            "/api/authentication",
            json={"user": {"username": "userb2", "email": "userb2@example.com", "password": "pass1234"}},
        )
        client.post(
            "/api/authentication/login",
            json={"user": {"email": "userb2@example.com", "password": "pass1234"}},
        )
        client.post(SUBMISSIONS_URL, json=sample_submission_payload)

        # User B should only see their own submission
        resp = client.get(SUBMISSIONS_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1

    def test_list_requires_auth(self, client):
        resp = client.get(SUBMISSIONS_URL)
        assert resp.status_code == 401

    def test_list_filter_unknown_slug_returns_empty(self, auth_client):
        resp = auth_client.get(f"{SUBMISSIONS_URL}?problem_slug=does-not-exist")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["submissions"] == []
