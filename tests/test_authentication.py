import pytest


REGISTER_URL = "/api/authentication"
LOGIN_URL = "/api/authentication/login"

VALID_USER = {
    "user": {
        "username": "alice",
        "email": "alice@example.com",
        "password": "securepass",
    }
}


class TestRegister:
    def test_register_success(self, client):
        resp = client.post(REGISTER_URL, json=VALID_USER)
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "alice"
        assert data["email"] == "alice@example.com"
        assert "access_token" not in data  # token is in cookie, not body

    def test_register_sets_auth_cookie(self, client):
        resp = client.post(REGISTER_URL, json=VALID_USER)
        assert resp.status_code == 201
        assert "access_token" in resp.cookies

    def test_register_duplicate_email(self, client):
        client.post(REGISTER_URL, json=VALID_USER)
        duplicate = {
            "user": {
                "username": "alice2",
                "email": "alice@example.com",  # same email
                "password": "pass",
            }
        }
        resp = client.post(REGISTER_URL, json=duplicate)
        assert resp.status_code == 400
        assert "Email" in resp.json()["errors"][0]

    def test_register_duplicate_username(self, client):
        client.post(REGISTER_URL, json=VALID_USER)
        duplicate = {
            "user": {
                "username": "alice",  # same username
                "email": "other@example.com",
                "password": "pass",
            }
        }
        resp = client.post(REGISTER_URL, json=duplicate)
        assert resp.status_code == 400
        assert "User name" in resp.json()["errors"][0]

    def test_register_invalid_email(self, client):
        payload = {
            "user": {
                "username": "bob",
                "email": "not-an-email",
                "password": "pass",
            }
        }
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 422

    def test_register_missing_fields(self, client):
        resp = client.post(REGISTER_URL, json={"user": {"email": "a@b.com"}})
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, registered_user):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": registered_user["email"], "password": registered_user["password"]}},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == registered_user["username"]
        assert data["email"] == registered_user["email"]

    def test_login_sets_auth_cookie(self, client, registered_user):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": registered_user["email"], "password": registered_user["password"]}},
        )
        assert resp.status_code == 200
        assert "access_token" in resp.cookies

    def test_login_wrong_password(self, client, registered_user):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": registered_user["email"], "password": "wrongpassword"}},
        )
        assert resp.status_code == 400

    def test_login_unknown_email(self, client):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": "nobody@example.com", "password": "pass"}},
        )
        assert resp.status_code == 400

    def test_login_invalid_email_format(self, client):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": "not-an-email", "password": "pass"}},
        )
        assert resp.status_code == 422
