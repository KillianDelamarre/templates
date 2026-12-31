"""What happens when two requests overlap. These save for real, unlike the other tests."""

from collections.abc import Callable
from threading import Thread

from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db import get_engine
from app.main import app
from app.models import Role, User
from app.security import hash_password
from tests.conftest import sign_in


def during(user_id: int, change: dict, request: Callable[[], Response]) -> Response:
    """Sends a request while a change to a user is under way but not saved yet."""
    answers: list[Response] = []
    thread = Thread(target=lambda: answers.append(request()))
    with Session(get_engine()) as db:
        db.execute(update(User).where(User.id == user_id).values(change))
        thread.start()
        thread.join(timeout=0.5)
        db.commit()
    thread.join(timeout=10)
    return answers[0]


def test_old_password_stops_working_during_a_change(ids: dict[str, int]) -> None:
    change = {"password_hash": hash_password("a-brand-new-password")}
    assert during(ids["ann"], change, lambda: sign_in("ann")).status_code == 401


def test_two_admins_cannot_remove_each_other(ids: dict[str, int]) -> None:
    with Session(get_engine()) as db:
        db.execute(update(User).where(User.id.in_(ids.values())).values(role=Role.admin))
        db.commit()
    bob = TestClient(app, headers={"Authorization": f"Bearer {sign_in('bob').json()['token']}"})
    path = f"/admin/users/{ids['ann']}"
    answer = during(ids["bob"], {"role": Role.user}, lambda: bob.patch(path, json={"role": "user"}))
    assert answer.status_code == 403
