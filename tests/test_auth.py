import uuid

import jwt

from tests.conftest import TEST_JWT_SECRET


def test_register_returns_the_new_users_id_and_email(client):
    response = client.post(
        "/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"}
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email"}
    assert body["email"] == "reviewer@example.com"
    uuid.UUID(body["id"])


def test_login_returns_an_hs256_token_whose_subject_is_the_user(client):
    registered = client.post(
        "/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"}
    ).json()

    response = client.post(
        "/auth/login", data={"username": "reviewer@example.com", "password": "correct-horse"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert jwt.get_unverified_header(body["access_token"])["alg"] == "HS256"
    claims = jwt.decode(body["access_token"], TEST_JWT_SECRET, algorithms=["HS256"])
    assert claims["sub"] == registered["id"]


def test_login_with_a_wrong_password_returns_401(client):
    client.post("/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"})

    response = client.post(
        "/auth/login", data={"username": "reviewer@example.com", "password": "wrong-horse"}
    )

    assert response.status_code == 401


def test_login_with_an_unknown_email_returns_401(client):
    response = client.post(
        "/auth/login", data={"username": "nobody@example.com", "password": "correct-horse"}
    )

    assert response.status_code == 401
