import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.main import app
from app.models import Item, Role, Token, User
from tests.conftest import PASSWORD, Person

NEW_PASSWORD = "a-brand-new-password"
Outbox = list[tuple[str, str, str]]
MakePerson = Callable[[], Person]


def emailed_token(outbox: Outbox, subject: str) -> str:
    text = next(text for _, title, text in reversed(outbox) if title == subject)
    match = re.search(r"token=(\S+)", text)
    assert match
    return match[1]


def sign_in(visitor: TestClient, email: str, password: str) -> int:
    body = {"email": email, "password": password}
    return visitor.post("/auth/sign-in", json=body).status_code


def test_every_route_needs_sign_in_unless_listed_here(visitor: TestClient) -> None:
    public = {
        "/health", "/auth/sign-up", "/auth/sign-in", "/auth/verify-email",
        "/auth/forgot-password", "/auth/reset-password",
    }  # fmt: skip
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if path not in public:
                url = re.sub(r"\{\w+\}", "1", path)
                assert visitor.request(method, url, json={}).status_code == 401, (method, path)


def test_sign_up_and_verify_email(
    visitor: TestClient, make_person: MakePerson, outbox: Outbox
) -> None:
    person = make_person()
    me = person.client.get("/users/me").json()
    assert (me["email"], me["role"], me["email_verified_at"]) == (person.email, "user", None)

    token = emailed_token(outbox, "Confirm your email")
    assert visitor.post("/auth/verify-email", json={"token": token}).status_code == 204
    assert person.client.get("/users/me").json()["email_verified_at"]
    assert visitor.post("/auth/verify-email", json={"token": token}).status_code == 400


def test_sign_up_rejects_taken_emails_and_short_passwords(
    visitor: TestClient, make_person: MakePerson
) -> None:
    email = make_person().email
    body = {"email": email.upper(), "password": PASSWORD}
    assert visitor.post("/auth/sign-up", json=body).status_code == 409
    body = {"email": "new@example.com", "password": "short"}
    assert visitor.post("/auth/sign-up", json=body).status_code == 422


def test_sign_out_ends_the_session(client: TestClient) -> None:
    assert client.post("/auth/sign-out").status_code == 204
    assert client.get("/users/me").status_code == 401


def test_expired_sessions_stop_working(client: TestClient, db: Session) -> None:
    db.execute(update(Token).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert client.get("/users/me").status_code == 401


def test_sign_in_does_not_reveal_which_emails_exist(
    visitor: TestClient, make_person: MakePerson
) -> None:
    wrong, unknown = (
        visitor.post("/auth/sign-in", json={"email": email, "password": "wrong-password"})
        for email in (make_person().email, "nobody@example.com")
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_guessing_passwords_gets_blocked(visitor: TestClient, make_person: MakePerson) -> None:
    person, other = make_person(), make_person()
    codes = [sign_in(visitor, person.email, "wrong-password") for _ in range(10)]
    assert codes[-1] == 429
    assert sign_in(visitor, person.email, PASSWORD) == 429
    assert sign_in(visitor, other.email, PASSWORD) == 200


def test_reset_password(visitor: TestClient, make_person: MakePerson, outbox: Outbox) -> None:
    person = make_person()
    key = {"X-API-Key": person.client.post("/api-keys", json={"name": "k"}).json()["key"]}
    assert visitor.post("/auth/forgot-password", json={"email": person.email}).status_code == 202
    body = {"token": emailed_token(outbox, "Reset your password"), "password": NEW_PASSWORD}
    assert visitor.post("/auth/reset-password", json=body).status_code == 204

    assert person.client.get("/users/me").status_code == 401
    assert visitor.get("/users/me", headers=key).status_code == 401
    assert sign_in(visitor, person.email, PASSWORD) == 401
    assert sign_in(visitor, person.email, NEW_PASSWORD) == 200
    assert visitor.post("/auth/reset-password", json=body).status_code == 400


def test_sending_email_does_not_hold_a_connection(
    visitor: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    held: list[bool] = []
    monkeypatch.setattr("app.email.send_email", lambda *_: held.append(db.in_transaction()))
    body = {"email": "slow@example.com", "password": PASSWORD}
    visitor.post("/auth/sign-up", json=body)
    visitor.post("/auth/forgot-password", json=body)
    assert held == [False, False]


def test_forgot_password_does_not_reveal_or_flood(
    visitor: TestClient, make_person: MakePerson, outbox: Outbox
) -> None:
    email = make_person().email
    outbox.clear()
    answers = [
        visitor.post("/auth/forgot-password", json={"email": address})
        for address in ("nobody@example.com", *[email] * 5)
    ]
    assert {(answer.status_code, answer.text) for answer in answers} == {(202, "null")}
    assert [to for to, *_ in outbox] == [email] * 3


def test_tokens_only_work_for_their_purpose(
    visitor: TestClient, make_person: MakePerson, outbox: Outbox
) -> None:
    make_person()
    token = emailed_token(outbox, "Confirm your email")
    body = {"token": token, "password": NEW_PASSWORD}
    assert visitor.post("/auth/reset-password", json=body).status_code == 400
    headers = {"Authorization": f"Bearer {token}"}
    assert visitor.get("/users/me", headers=headers).status_code == 401


def test_change_password_signs_out_other_devices(
    visitor: TestClient, make_person: MakePerson
) -> None:
    person = make_person()
    body = {"email": person.email, "password": PASSWORD}
    other_device = {
        "Authorization": "Bearer " + visitor.post("/auth/sign-in", json=body).json()["token"]
    }

    change = {"current_password": "wrong-password", "new_password": NEW_PASSWORD}
    assert person.client.post("/auth/change-password", json=change).status_code == 403
    change["current_password"] = PASSWORD
    person.client.post("/api-keys", json={"name": "script"})
    changed = person.client.post("/auth/change-password", json=change)
    assert (changed.status_code, changed.json()) == (200, {"api_keys": 1})
    assert person.client.get("/users/me").status_code == 200
    assert visitor.get("/users/me", headers=other_device).status_code == 401


def test_delete_account_removes_its_data(client: TestClient, db: Session) -> None:
    client.post("/items", json={"name": "Mine"})
    assert client.post("/users/me/delete", json={"password": "wrong"}).status_code == 403
    assert client.post("/users/me/delete", json={"password": PASSWORD}).status_code == 204
    assert client.get("/users/me").status_code == 401
    assert db.scalar(select(func.count()).select_from(Item)) == 0


def test_api_keys_act_as_the_user_but_cannot_manage_the_account(
    visitor: TestClient, make_person: MakePerson
) -> None:
    owner, other = make_person().client, make_person().client
    created = owner.post("/api-keys", json={"name": "script"}).json()
    headers = {"X-API-Key": created["key"]}

    owner.post("/items", json={"name": "Shared"})
    assert [item["name"] for item in visitor.get("/items", headers=headers).json()] == ["Shared"]
    assert visitor.get("/api-keys", headers=headers).status_code == 401
    body = {"password": PASSWORD}
    assert visitor.post("/users/me/delete", headers=headers, json=body).status_code == 401
    assert "key" not in owner.get("/api-keys").json()[0]

    path = f"/api-keys/{created['id']}"
    assert other.delete(path).status_code == 404
    assert owner.delete(path).status_code == 204
    assert visitor.get("/items", headers=headers).status_code == 401


def test_admins_can_manage_others(
    visitor: TestClient, make_person: MakePerson, db: Session
) -> None:
    admin, person = make_person(), make_person()
    ids = {user.email: user.id for user in db.scalars(select(User))}
    path = f"/admin/users/{ids[person.email]}"
    key = {"X-API-Key": person.client.post("/api-keys", json={"name": "k"}).json()["key"]}

    assert admin.client.get("/admin/users").status_code == 403
    assert admin.client.patch(path, json={"role": "admin"}).status_code == 403
    db.execute(update(User).where(User.email == admin.email).values(role=Role.admin))
    db.expire_all()
    assert len(admin.client.get("/admin/users").json()) == 2

    # Disabling someone cuts off every way in, straight away.
    assert admin.client.patch(path, json={"disabled": True}).json()["disabled_at"]
    assert person.client.get("/users/me").status_code == 401
    assert visitor.get("/users/me", headers=key).status_code == 401
    assert sign_in(visitor, person.email, PASSWORD) == 401
    admin.client.patch(path, json={"disabled": False})
    assert sign_in(visitor, person.email, PASSWORD) == 200

    # There is always an admin left.
    body = {"password": PASSWORD}
    assert admin.client.post("/users/me/delete", json=body).status_code == 409
    own = f"/admin/users/{ids[admin.email]}"
    assert admin.client.patch(own, json={"role": "user"}).status_code == 400
