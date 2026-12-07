"""Pytest fixtures for AI TrustCheck."""

import re

import pytest

from app import create_app
from config import TestingConfig
from models import db


@pytest.fixture
def app():
    """Create a fresh Flask app with an isolated in-memory database."""
    test_app = create_app(TestingConfig)
    with test_app.app_context():
        db.create_all()
    yield test_app
    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return a Flask test client."""
    return app.test_client()


def extract_csrf_token(html_bytes: bytes) -> str:
    """Extract CSRF token from HTML form input or meta tag."""
    html = html_bytes.decode("utf-8", errors="ignore")
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if match:
        return match.group(1)
    meta_match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
    if meta_match:
        return meta_match.group(1)
    raise AssertionError("CSRF token not found in response HTML")


def signup_and_login(client, name="Test User", email="test@example.com", password="Password123!"):
    """Helper to register and sign in a test user."""
    signup_page = client.get("/signup")
    token = extract_csrf_token(signup_page.data)
    res_signup = client.post(
        "/signup",
        data={
            "csrf_token": token,
            "name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )
    assert res_signup.status_code == 200

    login_page = client.get("/login")
    token = extract_csrf_token(login_page.data)
    res_login = client.post(
        "/login",
        data={
            "csrf_token": token,
            "email": email,
            "password": password,
        },
        follow_redirects=True,
    )
    assert res_login.status_code == 200
    return res_login
