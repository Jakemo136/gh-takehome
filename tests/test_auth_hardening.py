from datetime import datetime, timedelta, timezone

import jwt
import pytest

from tests.conftest import TEST_JWT_SECRET


def test_registering_an_email_that_already_exists_returns_409(client):
    first = client.post("/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"})
    assert first.status_code == 201

    response = client.post(
        "/auth/register", json={"email": "reviewer@example.com", "password": "another-horse"}
    )

    assert response.status_code == 409


@pytest.fixture
def user_id(client):
    registered = client.post(
        "/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"}
    )
    return registered.json()["id"]


def in_an_hour():
    return datetime.now(timezone.utc) + timedelta(hours=1)


def list_orders(client, token):
    return client.get("/orders", headers={"Authorization": f"Bearer {token}"})


def test_a_token_for_the_user_signed_with_the_secret_lists_their_orders(client, user_id):
    token = jwt.encode({"sub": user_id, "exp": in_an_hour()}, TEST_JWT_SECRET, algorithm="HS256")

    assert list_orders(client, token).status_code == 200


def test_an_expired_token_returns_401(client, user_id):
    expired = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode({"sub": user_id, "exp": expired}, TEST_JWT_SECRET, algorithm="HS256")

    assert list_orders(client, token).status_code == 401


def test_a_token_signed_with_another_secret_returns_401(client, user_id):
    token = jwt.encode(
        {"sub": user_id, "exp": in_an_hour()}, "some-other-secret-of-at-least-32-bytes", algorithm="HS256"
    )

    assert list_orders(client, token).status_code == 401


def test_an_alg_none_token_returns_401(client, user_id):
    token = jwt.encode({"sub": user_id, "exp": in_an_hour()}, None, algorithm="none")

    assert list_orders(client, token).status_code == 401


def test_a_token_signed_with_the_secret_under_hs512_returns_401(client, user_id):
    token = jwt.encode({"sub": user_id, "exp": in_an_hour()}, TEST_JWT_SECRET, algorithm="HS512")

    assert list_orders(client, token).status_code == 401


def test_login_issues_a_token_that_expires_in_60_minutes(client, user_id):
    before = datetime.now(timezone.utc)

    response = client.post(
        "/auth/login", data={"username": "reviewer@example.com", "password": "correct-horse"}
    )

    claims = jwt.decode(response.json()["access_token"], TEST_JWT_SECRET, algorithms=["HS256"])
    lifetime = datetime.fromtimestamp(claims["exp"], timezone.utc) - before
    assert timedelta(minutes=59) < lifetime <= timedelta(minutes=60, seconds=5)
