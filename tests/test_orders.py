import uuid

import pytest

ANY_ID = str(uuid.uuid4())


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/orders"),
        ("POST", "/orders/upload"),
        ("GET", f"/orders/{ANY_ID}"),
        ("PATCH", f"/orders/{ANY_ID}"),
        ("DELETE", f"/orders/{ANY_ID}"),
    ],
)
@pytest.mark.parametrize("authorization", [None, "Bearer not-a-jwt"])
def test_every_order_route_rejects_a_missing_or_invalid_token(client, method, path, authorization):
    headers = {"Authorization": authorization} if authorization else {}

    response = client.request(method, path, headers=headers)

    assert response.status_code == 401


def test_an_uploaded_order_reads_back_unchanged(client, login, upload, claude):
    headers = login()
    uploaded = upload(headers).json()

    response = client.get(f"/orders/{uploaded['id']}", headers=headers)

    assert response.status_code == 200
    assert response.json() == uploaded


def test_list_returns_only_the_callers_orders_newest_first_with_paging(client, login, upload, claude):
    mine = login("mine@example.com")
    theirs = login("theirs@example.com")
    upload(mine, filename="first.pdf")
    upload(theirs, filename="theirs.pdf")
    upload(mine, filename="second.pdf")

    listed = client.get("/orders", headers=mine)
    paged = client.get("/orders", params={"limit": 1, "offset": 1}, headers=mine)

    assert listed.status_code == 200
    assert [order["filename"] for order in listed.json()] == ["second.pdf", "first.pdf"]
    assert [order["filename"] for order in paged.json()] == ["first.pdf"]


def test_patch_replaces_a_field_value_and_the_change_persists(client, login, upload, claude):
    headers = login()
    uploaded = upload(headers).json()

    patched = client.patch(f"/orders/{uploaded['id']}", json={"patient_first_name": "Marie"}, headers=headers)
    reread = client.get(f"/orders/{uploaded['id']}", headers=headers).json()

    assert patched.status_code == 200
    assert patched.json()["fields"]["patient_first_name"]["value"] == "Marie"
    assert reread["fields"]["patient_first_name"]["value"] == "Marie"
    assert reread["fields"]["patient_first_name"]["occurrences"] == uploaded["fields"]["patient_first_name"]["occurrences"]
    assert reread["fields"]["patient_dob"] == uploaded["fields"]["patient_dob"]


def test_delete_removes_the_order(client, login, upload, claude):
    headers = login()
    uploaded = upload(headers).json()

    deleted = client.delete(f"/orders/{uploaded['id']}", headers=headers)

    assert deleted.status_code == 204
    assert client.get(f"/orders/{uploaded['id']}", headers=headers).status_code == 404
    assert client.get("/orders", headers=headers).json() == []


@pytest.mark.parametrize(
    ("method", "body"),
    [("GET", None), ("PATCH", {"patient_first_name": "Mallory"}), ("DELETE", None)],
)
def test_another_users_order_returns_404_and_is_left_untouched(client, login, upload, claude, method, body):
    owner = login("owner@example.com")
    intruder = login("intruder@example.com")
    uploaded = upload(owner).json()

    response = client.request(method, f"/orders/{uploaded['id']}", json=body, headers=intruder)

    assert response.status_code == 404
    assert client.get(f"/orders/{uploaded['id']}", headers=owner).json() == uploaded
