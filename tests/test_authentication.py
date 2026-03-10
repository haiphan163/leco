from datetime import datetime, timedelta, timezone

import pytest

REGISTER_URL = "/api/authentication"
LOGIN_URL = "/api/authentication/login"
REFRESH_URL = "/api/authentication/refresh"
LOGOUT_URL = "/api/authentication/logout"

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

    def test_register_sets_refresh_cookie(self, client):
        resp = client.post(REGISTER_URL, json=VALID_USER)
        assert resp.status_code == 201
        assert "refresh_token" in resp.cookies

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

    def test_login_sets_refresh_cookie(self, client, registered_user):
        resp = client.post(
            LOGIN_URL,
            json={"user": {"email": registered_user["email"], "password": registered_user["password"]}},
        )
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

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


class TestRefresh:
    def test_refresh_success(self, auth_client, registered_user):
        resp = auth_client.post(REFRESH_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == registered_user["username"]
        assert data["email"] == registered_user["email"]
        assert "access_token" in resp.cookies
        assert "refresh_token" in resp.cookies

    def test_refresh_rotates_token(self, auth_client):
        old_rt = auth_client.cookies.get("refresh_token")
        assert old_rt is not None
        resp = auth_client.post(REFRESH_URL)
        assert resp.status_code == 200
        new_rt = resp.cookies.get("refresh_token")
        assert new_rt != old_rt

    def test_refresh_old_token_revoked_after_rotation(self, auth_client):
        old_rt = auth_client.cookies.get("refresh_token")
        auth_client.post(REFRESH_URL)  # rotates token
        # Replay old token
        auth_client.cookies.set("refresh_token", old_rt)
        resp = auth_client.post(REFRESH_URL)
        assert resp.status_code == 401
        assert "revoked" in resp.json()["errors"][0].lower()

    def test_refresh_without_cookie(self, client):
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 401

    def test_refresh_invalid_token(self, client):
        client.cookies.set("refresh_token", "not-a-real-token")
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 401

    def test_refresh_expired_token(self, client, registered_user, db_session):
        from app.db.repositories.refresh_tokens import RefreshTokenRepository
        from app.db.repositories.users import UserRepository

        users_repo = UserRepository(session=db_session)
        user = users_repo.get_user_by_email(registered_user["email"])

        rt_repo = RefreshTokenRepository(session=db_session)
        expired_rt = rt_repo.create_refresh_token(
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) - timedelta(days=1),
        )
        client.cookies.set("refresh_token", expired_rt.token)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 401
        assert "expired" in resp.json()["errors"][0].lower()


class TestLogout:
    def test_logout_returns_204(self, auth_client):
        resp = auth_client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_clears_access_cookie(self, auth_client):
        resp = auth_client.post(LOGOUT_URL)
        assert resp.status_code == 204
        # Cookie should be deleted (empty value set by delete_cookie)
        assert auth_client.cookies.get("access_token") in (None, "")

    def test_logout_revokes_refresh_token(self, auth_client):
        old_rt = auth_client.cookies.get("refresh_token")
        auth_client.post(LOGOUT_URL)
        # Restore the old refresh token and try to refresh
        auth_client.cookies.set("refresh_token", old_rt)
        resp = auth_client.post(REFRESH_URL)
        assert resp.status_code == 401

    def test_logout_without_cookie_is_idempotent(self, client):
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_twice_is_idempotent(self, auth_client):
        auth_client.post(LOGOUT_URL)
        resp = auth_client.post(LOGOUT_URL)
        assert resp.status_code == 204
