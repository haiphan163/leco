from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

SQLITE_URL = "sqlite://"


@pytest.fixture
def db_session():
    # Import after patching to avoid module-level engine connecting to postgres
    from app.db.base import Base
    from app.models.domain.problems import Problem  # noqa: F401 - register model
    from app.models.domain.refresh_tokens import RefreshToken  # noqa: F401 - register model
    from app.models.domain.submissions import Submission  # noqa: F401 - register model
    from app.models.domain.users import UserInDB  # noqa: F401 - register model

    engine = create_engine(
        SQLITE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def client(db_session):
    from app.db.session import get_db
    from app.main import application

    def override_get_db():
        yield db_session

    application.dependency_overrides[get_db] = override_get_db

    # Prevent startup event from connecting to real postgres
    with patch("app.main.init_db"):
        with TestClient(application) as c:
            yield c

    application.dependency_overrides.clear()


@pytest.fixture
def registered_user(client):
    payload = {
        "user": {
            "username": "testuser",
            "email": "test@example.com",
            "password": "password123",
        }
    }
    resp = client.post("/api/authentication", json=payload)
    assert resp.status_code == 201
    return {"username": "testuser", "email": "test@example.com", "password": "password123"}


@pytest.fixture
def auth_client(client, registered_user):
    """Client with auth cookie set via login."""
    resp = client.post(
        "/api/authentication/login",
        json={"user": {"email": registered_user["email"], "password": registered_user["password"]}},
    )
    assert resp.status_code == 200
    # Cookie is set automatically by TestClient
    return client


@pytest.fixture
def sample_submission_payload():
    return {
        "submission": {
            "problem_slug": "two-sum",
            "code": "def twoSum(nums, target): pass",
            "language": "python",
        }
    }


@pytest.fixture
def sample_problem_payload():
    return {
        "problem": {
            "title": "Two Sum",
            "description": "Given an array of integers, return indices of two numbers that add up to target.",
            "difficulty": "easy",
            "tags": ["array", "hash-table"],
            "examples": [
                {
                    "input": "nums = [2,7,11,15], target = 9",
                    "output": "[0,1]",
                    "explanation": "nums[0] + nums[1] == 9",
                }
            ],
            "constraints": "2 <= nums.length <= 10^4",
        }
    }
