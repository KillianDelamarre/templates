#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pytest>=9.2", "pytest-xdist>=3.6", "polars>=2.2", "psycopg[binary]>=3.3"]
# ///
"""Runs every script the way you would. Run with: uv run scripts/test_scripts.py"""

import json
import os
import subprocess
import sys
import threading
import uuid
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qsl

import polars as pl
import psycopg
import pytest

SCRIPTS = Path(__file__).parent
ORDERS = "id,zip,amount,day\n1,01234,10.5,2026-01-01\n2,98765,20,2026-01-02\n3,00001,,2026-01-03\n"


def run(script: str, *args: object, code: int = 0, **env: str) -> str:
    result = subprocess.run(
        ["uv", "run", "--script", SCRIPTS / script, *map(str, args)],
        capture_output=True,
        text=True,
        env={**os.environ, **env},
    )
    output = result.stdout + result.stderr
    assert result.returncode == code, output
    return output


@pytest.fixture
def orders(tmp_path: Path) -> Path:
    path = tmp_path / "orders.csv"
    path.write_text(ORDERS)
    return path


def test_convert_keeps_values_through_every_format(orders: Path, tmp_path: Path) -> None:
    previous = orders
    for kind in ("parquet", "xlsx", "ndjson", "json", "tsv", "csv"):
        output = tmp_path / f"copy.{kind}"
        run("convert.py", previous, output)
        previous = output
    result = pl.read_csv(previous, schema_overrides={"zip": pl.String})
    assert result["zip"].to_list() == ["01234", "98765", "00001"]
    assert result["amount"].to_list() == [10.5, 20, None]
    assert result["day"].to_list()[0].startswith("2026-01-01")
    assert "already exists" in run("convert.py", orders, previous, code=1)


def test_awkward_files_are_understood(tmp_path: Path) -> None:
    old = tmp_path / "old.csv"
    old.write_bytes('id;name;amount\n1;Ren\xe9e;10,5\n2;"a;b";3\n'.encode("cp1252"))
    run("convert.py", old, tmp_path / "old.json")
    assert json.loads((tmp_path / "old.json").read_text()) == [
        {"id": 1, "name": "Ren\xe9e", "amount": 10.5},
        {"id": 2, "name": "a;b", "amount": 3},
    ]

    # 1,234 could be a thousand or a decimal, so it isn't guessed.
    unclear = tmp_path / "unclear.tsv"
    unclear.write_text("id\tprice\n1\t1,234\n2\t12,500\n")
    run("convert.py", unclear, tmp_path / "unclear.json")
    prices = [row["price"] for row in json.loads((tmp_path / "unclear.json").read_text())]
    assert prices == ["1,234", "12,500"]

    # Excel would round these.
    ids = tmp_path / "ids.csv"
    ids.write_text("card\n1234567890123456789\n12\n")
    run("convert.py", ids, tmp_path / "ids.xlsx")
    run("convert.py", tmp_path / "ids.xlsx", tmp_path / "back.csv")
    assert (tmp_path / "back.csv").read_text() == ids.read_text()

    (tmp_path / "empty.csv").touch()
    for name, message in (("missing.csv", "no file called"), ("empty.csv", "Can't read")):
        output = run("profile_data.py", tmp_path / name, code=1)
        assert message in output and "Traceback" not in output


def test_profile_points_out_problems(tmp_path: Path) -> None:
    path = tmp_path / "messy.csv"
    rows = [f"{n % 7},Paris,{n}" for n in range(20)] + ["9000,paris ,20", "9000,paris ,20", ",,21"]
    path.write_text("amount,city,n\n" + "\n".join(rows))
    output = run("profile_data.py", path)
    assert "23 rows, 3 columns, 1 duplicate rows" in output
    for note in ("far from the rest", "with extra spaces", "same text in different cases"):
        assert note in output


def test_compare_finds_each_kind_of_difference(orders: Path, tmp_path: Path) -> None:
    new, out = tmp_path / "new.csv", tmp_path / "changes.csv"
    new.write_text(
        "id,zip,amount,day\n1,01234,10.50,2026-01-01\n2,98765,25,2026-01-02\n4,11111,1,2026-01-04\n"
    )
    output = run("compare.py", orders, new, "--key", "id", "--out", out, code=1)
    assert "1 added, 1 removed, 1 changed" in output
    assert pl.read_csv(out).rows() == [(2, "amount", 20.0, 25.0)]
    assert "0 added, 0 removed, 0 changed" in run("compare.py", orders, orders, "--key", "id")
    tags = [tmp_path / "a.json", tmp_path / "b.json"]
    for path, tag in zip(tags, "xy", strict=True):
        path.write_text(json.dumps([{"id": 1, "tags": [tag]}]))
    assert "0 removed, 1 changed" in run("compare.py", *tags, "--key", "id", code=1)
    # Whole numbers match the same number written as a decimal, unless a digit really differs.
    orders.write_text("id,n\n1,1234567890123456789\n2,5\n")
    new.write_text("id,n\n1.0,1234567890123456768.0\n2.0,5.0\n")
    assert "0 removed, 1 changed" in run("compare.py", orders, new, "--key", "id", code=1)
    new.write_text("id,zip\n1,01234\n1,01234\n")
    assert "doesn't identify each row" in run("compare.py", orders, new, "--key", "id", code=1)


def test_sql_joins_files(orders: Path, tmp_path: Path) -> None:
    cities = tmp_path / "cities.json"
    cities.write_text(json.dumps([{"zip": "01234", "city": "Acton"}]))
    out = tmp_path / "joined.csv"
    run(
        "sql.py",
        "select id, city from orders join cities using (zip)",
        orders,
        cities,
        "--out",
        out,
    )
    assert pl.read_csv(out).rows() == [(1, "Acton")]
    for query in ("select * from nope", "select cast(zip || 'nope' as int) from orders"):
        output = run("sql.py", query, orders, code=1)
        assert "nope" in output and "Traceback" not in output


@pytest.fixture
def database() -> Iterator[str]:
    name = f"scripts_test_{uuid.uuid4().hex[:8]}"
    try:
        admin = psycopg.connect("postgresql://localhost/postgres", autocommit=True)
    except psycopg.OperationalError:
        pytest.skip("Postgres isn't running")
    admin.execute(f"create database {name}")
    yield f"postgresql://localhost/{name}"
    admin.execute(f"drop database {name}")
    admin.close()


def test_postgres_round_trip(database: str, orders: Path, tmp_path: Path) -> None:
    def postgres(*args: object, code: int = 0) -> str:
        return run("postgres.py", *args, code=code, DATABASE_URL=database)

    postgres("load", orders, "orders")
    assert "already exists" in postgres("load", orders, "orders", code=1)
    postgres("load", orders, "orders", "--append")
    postgres("export", "select count(*) as n from orders", tmp_path / "n.csv")
    assert pl.read_csv(tmp_path / "n.csv").item() == 6
    postgres("load", orders, "orders", "--replace")
    postgres("export", "orders", tmp_path / "back.parquet")
    back = pl.read_parquet(tmp_path / "back.parquet")
    assert back["zip"].to_list() == ["01234", "98765", "00001"]
    assert back["amount"].to_list() == [10.5, 20, None]
    assert back.schema["day"] == pl.Date

    query = """select gen_random_uuid() as id, '{"a": 1}'::jsonb as j, '1.2.3.4'::inet as ip,
        interval '1 day' as i union all select null, '[2]', null, null"""
    for kind in ("csv", "parquet", "json"):
        postgres("export", query, tmp_path / f"types.{kind}")
    assert pl.read_parquet(tmp_path / "types.parquet")["j"].to_list() == ['{"a": 1}', "[2]"]

    # A bad row leaves the table untouched, and an export can't change data.
    orders.write_text("id,zip,amount,day\n9,x,1,2026-01-01\n10,x,oops,2026-01-01\n")
    postgres("load", orders, "orders", "--append", code=1)
    assert "read-only" in postgres(
        "export", "delete from orders returning id", tmp_path / "x.csv", code=1
    )
    postgres("export", "select count(*) as n from orders", tmp_path / "n.csv", "--force")
    assert pl.read_csv(tmp_path / "n.csv").item() == 3


@pytest.fixture
def api() -> Iterator[str]:
    failures = [503]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path, _, query = self.path.partition("?")
            params = dict(parse_qsl(query))
            page = int(params.get("page", 1))
            status, headers, body = 200, {}, None
            if self.headers.get("authorization") != "Bearer secret":
                status = 401
            elif path == "/numbered" and params.get("only") == "first":
                body = [{"id": 1}] if page == 1 else []
            elif path == "/numbered":
                body = [{"id": page, "tags": ["a"]}] if page <= 3 else []
            elif path == "/repeats":
                body = [{"id": min(page, 3)}]
            elif path == "/linked":
                body = [{"id": page}]
                if page < 3:
                    headers["link"] = f'</linked?page={page + 1}>; rel="next"'
            elif path == "/field":
                body = {
                    "data": [{"id": page}],
                    "paging": {"next": f"/field?page={page + 1}" if page < 3 else None},
                }
            elif path == "/elsewhere":
                body = {"data": [], "paging": {"next": "https://example.com/steal"}}
            elif path == "/busy":
                status, body = (failures.pop() if failures else 200), [{"id": 1}]
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_fetch_api_reads_every_page(api: str, tmp_path: Path) -> None:
    def fetch(path: str, *args: object, code: int = 0, token: str = "secret") -> tuple[str, list]:
        out = tmp_path / f"{uuid.uuid4().hex}.json"
        header = ("--header", "Authorization: Bearer $TOKEN")
        output = run("fetch_api.py", api + path, out, *header, *args, code=code, TOKEN=token)
        return output, [row["id"] for row in json.loads(out.read_text())] if out.exists() else []

    assert fetch("/numbered", "--page", "page")[1] == [1, 2, 3]
    assert fetch("/numbered?only=first", "--page", "page")[1] == [1]
    assert fetch("/repeats", "--page", "page")[1] == [1, 2, 3]
    assert fetch("/linked")[1] == [1, 2, 3]
    assert fetch("/field", "--items", "data", "--next", "paging.next")[1] == [1, 2, 3]
    assert fetch("/busy")[1] == [1]
    assert (
        "different site"
        in fetch("/elsewhere", "--items", "data", "--next", "paging.next", code=1)[0]
    )
    assert "401" in fetch("/linked", token="wrong", code=1)[0]
    assert "--items" in fetch("/field", code=1)[0]

    out = tmp_path / "rows.csv"
    unset = ("--header", "Authorization: Bearer $NOT_SET_ANYWHERE")
    output = run("fetch_api.py", f"{api}/linked", out, *unset, code=1)
    assert "$NOT_SET_ANYWHERE isn't set" in output
    run(
        "fetch_api.py",
        f"{api}/numbered",
        out,
        "--page",
        "page",
        "--header",
        "Authorization: Bearer secret",
    )
    assert pl.read_csv(out)["tags"].to_list() == ['["a"]'] * 3


def test_find_duplicates_lists_identical_files(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    for name, text in {"a.txt": "same", "sub/b.txt": "same", "c.txt": "diff"}.items():
        (tmp_path / name).write_text(text)
    (tmp_path / "link.txt").hardlink_to(tmp_path / "c.txt")
    output = run("find_duplicates.py", tmp_path)
    assert "a.txt" in output and "b.txt" in output and "c.txt" not in output
    assert "1 groups of duplicates, 4 B could be freed" in output


def test_rename_previews_then_applies(tmp_path: Path) -> None:
    def names() -> dict[str, str]:
        return {path.name: path.read_text() for path in tmp_path.iterdir()}

    for name in ("IMG_1.jpg", "IMG_2.jpg", "notes.txt"):
        (tmp_path / name).write_text(name)
    before = names()
    assert "IMG_1.jpg -> trip-1.jpg" in run("rename.py", tmp_path, r"IMG_(\d)", r"trip-\1")
    assert names() == before
    assert "Nothing was renamed" in run("rename.py", tmp_path, r"\d", "", "--apply", code=1)
    assert names() == before
    run("rename.py", tmp_path, r"IMG_(\d)", r"trip-\1", "--apply")
    assert names() == {
        "trip-1.jpg": "IMG_1.jpg",
        "trip-2.jpg": "IMG_2.jpg",
        "notes.txt": "notes.txt",
    }


def test_rename_can_shift_names_along(tmp_path: Path) -> None:
    for name in ("a", "aa", "aaa"):
        (tmp_path / name).write_text(name)
    run("rename.py", tmp_path, "^a", "aa", "--apply")
    assert {path.name: path.read_text() for path in tmp_path.iterdir()} == {
        "aa": "a",
        "aaa": "aa",
        "aaaa": "aaa",
    }


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-n", "4", "-p", "no:cacheprovider", *sys.argv[1:]]))
