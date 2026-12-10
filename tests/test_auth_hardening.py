def test_registering_an_email_that_already_exists_returns_409(client):
    first = client.post("/auth/register", json={"email": "reviewer@example.com", "password": "correct-horse"})
    assert first.status_code == 201

    response = client.post(
        "/auth/register", json={"email": "reviewer@example.com", "password": "another-horse"}
    )

    assert response.status_code == 409
