from collections.abc import Callable

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from tests.conftest import Person


def test_health(visitor: TestClient) -> None:
    assert visitor.get("/health").json() == {"status": "ok"}


def test_item_lifecycle(client: TestClient) -> None:
    created = client.post("/items", json={"name": "First"})
    assert created.status_code == 201
    path = f"/items/{created.json()['id']}"

    assert client.put(path, json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert client.get(path).json()["name"] == "Renamed"
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


def test_pagination_reaches_every_item_once(client: TestClient) -> None:
    ids = [client.post("/items", json={"name": str(n)}).json()["id"] for n in range(5)]
    seen, after = [], 0
    while page := client.get("/items", params={"limit": 2, "after": after}).json():
        seen += [item["id"] for item in page]
        after = seen[-1]
    assert seen == ids


def test_people_cannot_reach_each_others_items(make_person: Callable[[], Person]) -> None:
    owner, other = make_person().client, make_person().client
    path = f"/items/{owner.post('/items', json={'name': 'Private'}).json()['id']}"

    assert other.get("/items").json() == []
    assert other.get(path).status_code == 404
    assert other.put(path, json={"name": "Stolen"}).status_code == 404
    assert other.delete(path).status_code == 404
    assert owner.get(path).json()["name"] == "Private"


def test_invalid_input_is_rejected(client: TestClient) -> None:
    assert client.post("/items", json={"name": ""}).status_code == 422
    assert client.get("/items", params={"limit": 1000}).status_code == 422


def test_values_postgres_cannot_hold_are_rejected(client: TestClient) -> None:
    assert client.get(f"/items/{10**12}").status_code == 422


def test_zero_bytes_are_rejected(client: TestClient) -> None:
    assert client.post("/items", json={"name": "a\0b"}).status_code == 422


def test_migrations_match_the_models() -> None:
    command.check(Config(toml_file="pyproject.toml"))
