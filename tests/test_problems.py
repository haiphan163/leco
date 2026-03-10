import pytest


PROBLEMS_URL = "/api/problems"


class TestListProblems:
    def test_list_empty(self, client):
        resp = client.get(PROBLEMS_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["problems"] == []
        assert data["total"] == 0
        assert data["limit"] == 20
        assert data["offset"] == 0

    def test_list_returns_created_problems(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.get(PROBLEMS_URL)
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

    def test_list_pagination(self, auth_client, sample_problem_payload):
        # Create 3 problems
        for i in range(3):
            payload = dict(sample_problem_payload)
            payload["problem"] = dict(payload["problem"], title=f"Problem {i}")
            auth_client.post(PROBLEMS_URL, json=payload)

        resp = auth_client.get(PROBLEMS_URL, params={"limit": 2, "offset": 0})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["problems"]) == 2
        assert data["total"] == 3
        assert data["limit"] == 2

    def test_list_filter_by_difficulty(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)

        hard_payload = dict(sample_problem_payload)
        hard_payload["problem"] = dict(hard_payload["problem"], title="Hard Problem", difficulty="hard")
        auth_client.post(PROBLEMS_URL, json=hard_payload)

        resp = auth_client.get(PROBLEMS_URL, params={"difficulty": "easy"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["problems"][0]["difficulty"] == "easy"

    def test_list_filter_by_tag(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)

        other_payload = dict(sample_problem_payload)
        other_payload["problem"] = dict(
            other_payload["problem"], title="DP Problem", tags=["dynamic-programming"]
        )
        auth_client.post(PROBLEMS_URL, json=other_payload)

        resp = auth_client.get(PROBLEMS_URL, params={"tag": "array"})
        assert resp.status_code == 200
        assert resp.json()["total"] == 1


class TestGetProblem:
    def test_get_existing_problem(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.get(f"{PROBLEMS_URL}/two-sum")
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Two Sum"
        assert data["slug"] == "two-sum"
        assert data["difficulty"] == "easy"
        assert "array" in data["tags"]

    def test_get_problem_not_found(self, client):
        resp = client.get(f"{PROBLEMS_URL}/nonexistent-slug")
        assert resp.status_code == 404

    def test_get_problem_response_shape(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.get(f"{PROBLEMS_URL}/two-sum")
        data = resp.json()
        for field in ("id", "title", "slug", "description", "difficulty", "tags", "examples", "constraints", "created_at", "updated_at"):
            assert field in data


class TestCreateProblem:
    def test_create_success(self, auth_client, sample_problem_payload):
        resp = auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Two Sum"
        assert data["slug"] == "two-sum"
        assert data["difficulty"] == "easy"
        assert data["tags"] == ["array", "hash-table"]
        assert len(data["examples"]) == 1

    def test_create_requires_auth(self, client, sample_problem_payload):
        resp = client.post(PROBLEMS_URL, json=sample_problem_payload)
        assert resp.status_code == 401

    def test_create_slug_generated_from_title(self, auth_client):
        payload = {
            "problem": {
                "title": "Longest Common Subsequence",
                "description": "...",
                "difficulty": "medium",
            }
        }
        resp = auth_client.post(PROBLEMS_URL, json=payload)
        assert resp.status_code == 201
        assert resp.json()["slug"] == "longest-common-subsequence"

    def test_create_invalid_difficulty(self, auth_client):
        payload = {
            "problem": {
                "title": "Test",
                "description": "...",
                "difficulty": "impossible",
            }
        }
        resp = auth_client.post(PROBLEMS_URL, json=payload)
        assert resp.status_code == 422

    def test_create_missing_required_fields(self, auth_client):
        resp = auth_client.post(PROBLEMS_URL, json={"problem": {"title": "Test"}})
        assert resp.status_code == 422

    def test_create_defaults_for_optional_fields(self, auth_client):
        payload = {
            "problem": {
                "title": "Minimal Problem",
                "description": "Just a description.",
                "difficulty": "hard",
            }
        }
        resp = auth_client.post(PROBLEMS_URL, json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["tags"] == []
        assert data["examples"] == []
        assert data["constraints"] == ""


class TestUpdateProblem:
    def test_update_title(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.put(
            f"{PROBLEMS_URL}/two-sum",
            json={"problem": {"title": "Two Sum Updated"}},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Two Sum Updated"
        assert data["slug"] == "two-sum-updated"

    def test_update_difficulty(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.put(
            f"{PROBLEMS_URL}/two-sum",
            json={"problem": {"difficulty": "medium"}},
        )
        assert resp.status_code == 200
        assert resp.json()["difficulty"] == "medium"

    def test_update_tags(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.put(
            f"{PROBLEMS_URL}/two-sum",
            json={"problem": {"tags": ["two-pointers"]}},
        )
        assert resp.status_code == 200
        assert resp.json()["tags"] == ["two-pointers"]

    def test_update_partial_leaves_other_fields(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.put(
            f"{PROBLEMS_URL}/two-sum",
            json={"problem": {"constraints": "Updated constraints"}},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["constraints"] == "Updated constraints"
        assert data["title"] == "Two Sum"  # unchanged
        assert data["difficulty"] == "easy"  # unchanged

    def test_update_requires_auth(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        auth_client.cookies.clear()
        resp = auth_client.put(
            f"{PROBLEMS_URL}/two-sum",
            json={"problem": {"title": "Hacked"}},
        )
        assert resp.status_code == 401

    def test_update_not_found(self, auth_client):
        resp = auth_client.put(
            f"{PROBLEMS_URL}/does-not-exist",
            json={"problem": {"title": "New title"}},
        )
        assert resp.status_code == 404


class TestDeleteProblem:
    def test_delete_success(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        resp = auth_client.delete(f"{PROBLEMS_URL}/two-sum")
        assert resp.status_code == 204

        # Confirm it's gone
        get_resp = auth_client.get(f"{PROBLEMS_URL}/two-sum")
        assert get_resp.status_code == 404

    def test_delete_requires_auth(self, auth_client, sample_problem_payload):
        auth_client.post(PROBLEMS_URL, json=sample_problem_payload)
        auth_client.cookies.clear()
        resp = auth_client.delete(f"{PROBLEMS_URL}/two-sum")
        assert resp.status_code == 401

    def test_delete_not_found(self, auth_client):
        resp = auth_client.delete(f"{PROBLEMS_URL}/does-not-exist")
        assert resp.status_code == 404
