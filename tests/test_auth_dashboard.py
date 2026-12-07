"""Phase 1-3 tests: app startup, authentication, CSRF, and dashboard."""

from models import User
from tests.conftest import extract_csrf_token, signup_and_login


def test_login_and_signup_pages_render(client):
    res_login = client.get("/login")
    res_signup = client.get("/signup")
    assert res_login.status_code == 200
    assert b"AI TrustCheck" in res_login.data
    assert res_signup.status_code == 200
    assert b"Create your account" in res_signup.data


def test_protected_dashboard_requires_login(client):
    res = client.get("/dashboard", follow_redirects=False)
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_signup_valid_hashes_password_and_normalizes_email(app, client):
    page = client.get("/signup")
    token = extract_csrf_token(page.data)

    res = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "name": "  Avery   Sharma ",
            "email": "  AVERY@Example.COM  ",
            "password": "StrongPassword123",
            "confirm_password": "StrongPassword123",
        },
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]

    with app.app_context():
        user = User.query.filter_by(email="avery@example.com").first()
        assert user is not None
        assert user.name == "Avery Sharma"
        assert user.password_hash != "StrongPassword123"
        assert user.password_hash.startswith(("scrypt:", "pbkdf2:"))


def test_signup_invalid_and_duplicate_email(client):
    page = client.get("/signup")
    token = extract_csrf_token(page.data)

    # Mismatched passwords and short password
    res_invalid = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "name": "A",
            "email": "bad-email",
            "password": "short",
            "confirm_password": "other",
        },
    )
    assert res_invalid.status_code == 400

    # Valid signup
    res_ok = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "name": "Samira Patel",
            "email": "samira@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert res_ok.status_code == 302

    # Duplicate email with different case
    page2 = client.get("/signup")
    token2 = extract_csrf_token(page2.data)
    res_dup = client.post(
        "/signup",
        data={
            "csrf_token": token2,
            "name": "Samira Patel",
            "email": "SAMIRA@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert res_dup.status_code == 409


def test_login_invalid_credentials_and_logout(client):
    signup_and_login(client, name="Jordan Lee", email="jordan@example.com", password="Password123!")

    # Logout using POST + CSRF
    dash = client.get("/dashboard")
    assert dash.status_code == 200
    assert b"Welcome, Jordan Lee" in dash.data
    assert b"No analyses yet" in dash.data

    csrf_token = extract_csrf_token(dash.data)
    res_logout = client.post("/logout", data={"csrf_token": csrf_token}, follow_redirects=False)
    assert res_logout.status_code == 302
    assert "/login" in res_logout.headers["Location"]

    # After logout, dashboard is blocked again
    dash_after = client.get("/dashboard", follow_redirects=False)
    assert dash_after.status_code == 302

    # Invalid password
    login_page = client.get("/login")
    login_token = extract_csrf_token(login_page.data)
    res_bad = client.post(
        "/login",
        data={
            "csrf_token": login_token,
            "email": "jordan@example.com",
            "password": "WrongPassword!",
        },
    )
    assert res_bad.status_code == 401
    assert b"Invalid email address or password." in res_bad.data


def test_csrf_protection_rejects_missing_token(client):
    res = client.post(
        "/login",
        data={"email": "nobody@example.com", "password": "Password123!"},
        follow_redirects=False,
    )
    assert res.status_code == 400


def test_404_page_renders(client):
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert b"Page Not Found" in res.data
