"""Tests for bug upvote and flag routes, run against the real D1 schema in SQLite."""

import json
import sqlite3
from pathlib import Path

import pytest

from handlers import bugs as bugs_handler
from libs.jwt_utils import encode_jwt
from utils import cors_headers

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
JWT_SECRET = "test-secret-key"


class _Response:
    def __init__(self, data, status=200):
        self.data = data
        self.status = status

    @classmethod
    def json(cls, data, status=200, **kwargs):
        return cls(data, status)


class _Result:
    def __init__(self, rows):
        self.results = rows


class _Statement:
    def __init__(self, conn, sql):
        self._conn = conn
        self._sql = sql
        self._params = ()

    def bind(self, *params):
        self._params = params
        return self

    async def first(self):
        row = self._conn.execute(self._sql, self._params).fetchone()
        return dict(row) if row else None

    async def all(self):
        return _Result([dict(row) for row in self._conn.execute(self._sql, self._params).fetchall()])

    async def run(self):
        self._conn.execute(self._sql, self._params)


class D1:
    """Minimal D1-like wrapper around an in-memory SQLite database."""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            self.conn.executescript(migration.read_text(encoding="utf-8"))
        for user_id in (1, 2, 3):
            self.conn.execute(
                "INSERT INTO users (id, password, email_encrypted, email_hash) VALUES (?, 'x', 'e', ?)",
                (user_id, f"hash-{user_id}"),
            )
        self.conn.execute("INSERT INTO bugs (id, url, description, user) VALUES (10, 'https://example.com', 'bug', 1)")
        self.before_insert = None

    def prepare(self, sql):
        if self.before_insert and sql.startswith("INSERT"):
            self.before_insert()
        return _Statement(self.conn, sql)

    def count(self, table, bug_id=10):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE bug_id = ?", (bug_id,)).fetchone()[0]


class Request:
    def __init__(self, method, user_id=None, token=None, scopes=None):
        self.method = method
        self.headers = {}
        if scopes is not None:
            self.api_key_scopes = scopes
        if user_id is not None:
            token = encode_jwt({"user_id": user_id}, JWT_SECRET)
        if token is not None:
            self.headers["Authorization"] = f"Bearer {token}"

    async def text(self):
        return ""


class Env:
    JWT_SECRET = JWT_SECRET


@pytest.fixture
def db(monkeypatch):
    database = D1()

    async def _get_db(_env):
        return database

    monkeypatch.setattr(bugs_handler, "get_db_safe", _get_db)
    monkeypatch.setattr(bugs_handler, "Response", _Response)
    monkeypatch.setattr(bugs_handler, "REACTION_RATE_LIMIT", {})
    return database


@pytest.fixture
def reaction_route(monkeypatch):
    """Record each request the reaction handler takes, to tell it apart from the plain bug routes."""
    handled = []
    real = getattr(bugs_handler, "set_bug_reaction", None)

    async def spy(*args, **kwargs):
        handled.append(args[4])
        return await real(*args, **kwargs)

    monkeypatch.setattr(bugs_handler, "set_bug_reaction", spy, raising=False)
    return handled


def body(resp):
    return json.loads(resp.body)


def error_message(resp):
    return body(resp)["message"]


def bug_is_hidden(db, bug_id=10):
    return db.conn.execute("SELECT is_hidden FROM bugs WHERE id = ?", (bug_id,)).fetchone()[0]


async def call(method, bug_id, reaction, user_id=None, token=None, prefix="", scopes=None):
    path = f"{prefix}/bugs/{bug_id}/{reaction}"
    return await bugs_handler.handle_bugs(
        Request(method, user_id=user_id, token=token, scopes=scopes), Env(), {"id": str(bug_id)}, {}, path
    )


REACTIONS = [
    ("upvote", "user_bug_upvotes", "upvoted", "upvotes"),
    ("flag", "user_bug_flags", "flagged", "flags"),
]


@pytest.mark.parametrize("reaction,table,state,count", REACTIONS)
class TestBugReactions:
    async def test_post_adds_one_for_the_user(self, db, reaction, table, state, count):
        resp = await call("POST", 10, reaction, user_id=1)

        assert resp.status == 201
        assert body(resp) == {"success": True, "data": {"bug_id": 10, state: True, count: 1}}
        row = db.conn.execute(f"SELECT user_id, bug_id FROM {table}").fetchall()
        assert [tuple(r) for r in row] == [(1, 10)]

    async def test_post_twice_keeps_one_per_user(self, db, reaction, table, state, count):
        await call("POST", 10, reaction, user_id=1)
        resp = await call("POST", 10, reaction, user_id=1)

        assert resp.status == 200
        assert body(resp)["data"][count] == 1
        assert db.count(table) == 1

    async def test_count_includes_other_users(self, db, reaction, table, state, count):
        await call("POST", 10, reaction, user_id=1)
        await call("POST", 10, reaction, user_id=2)
        resp = await call("POST", 10, reaction, user_id=3)

        assert body(resp)["data"][count] == 3

    async def test_delete_removes_only_the_users_own(self, db, reaction, table, state, count):
        await call("POST", 10, reaction, user_id=1)
        await call("POST", 10, reaction, user_id=2)
        resp = await call("DELETE", 10, reaction, user_id=1)

        assert resp.status == 200
        assert body(resp) == {"success": True, "data": {"bug_id": 10, state: False, count: 1}}
        remaining = db.conn.execute(f"SELECT user_id FROM {table}").fetchall()
        assert [r[0] for r in remaining] == [2]

    async def test_delete_without_one_is_a_no_op(self, db, reaction, table, state, count):
        resp = await call("DELETE", 10, reaction, user_id=1)

        assert resp.status == 200
        assert body(resp)["data"] == {"bug_id": 10, state: False, count: 0}

    async def test_delete_does_not_fall_through_to_bug_delete(self, db, reaction, table, state, count):
        # User 1 reports bug 10, so DELETE /bugs/10 would hide it.
        await call("DELETE", 10, reaction, user_id=1)

        is_hidden = db.conn.execute("SELECT is_hidden FROM bugs WHERE id = 10").fetchone()[0]
        assert is_hidden == 0

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    async def test_requires_sign_in(self, db, reaction_route, reaction, table, state, count, method):
        resp = await call(method, 10, reaction)

        assert resp.status == 401
        assert error_message(resp) == "Authentication required"
        assert reaction_route == [reaction]
        assert db.count(table) == 0
        assert bug_is_hidden(db) == 0

    @pytest.mark.parametrize("token", ["not-a-jwt", encode_jwt({"user_id": 1}, "wrong-secret")])
    async def test_rejects_invalid_token(self, db, reaction, table, state, count, token):
        resp = await call("POST", 10, reaction, token=token)

        assert resp.status == 401
        assert db.count(table) == 0

    async def test_rejects_purpose_scoped_token(self, db, reaction, table, state, count):
        token = encode_jwt({"user_id": 1, "purpose": "email_verification"}, JWT_SECRET)
        resp = await call("POST", 10, reaction, token=token)

        assert resp.status == 401
        assert db.count(table) == 0

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    async def test_api_key_without_write_scope_is_rejected(self, db, reaction, table, state, count, method):
        await call("POST", 10, reaction, user_id=1)
        resp = await call(method, 10, reaction, user_id=1, scopes=["read:bugs"])

        assert resp.status == 403
        assert db.count(table) == 1

    async def test_api_key_with_write_scope_is_allowed(self, db, reaction, table, state, count):
        resp = await call("POST", 10, reaction, user_id=1, scopes=["write:bugs"])

        assert resp.status == 201

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    async def test_unknown_bug_returns_404(self, db, reaction_route, reaction, table, state, count, method):
        resp = await call(method, 999, reaction, user_id=1)

        assert resp.status == 404
        assert error_message(resp) == "Bug not found"
        assert reaction_route == [reaction]
        assert db.count(table, bug_id=999) == 0
        assert bug_is_hidden(db) == 0

    @pytest.mark.parametrize("bug_id", ["abc", "1_0", "-3", "+10", " 10", "\u00b2"])
    async def test_invalid_bug_id_returns_400(self, db, reaction_route, reaction, table, state, count, bug_id):
        resp = await call("POST", bug_id, reaction, user_id=1)

        assert resp.status == 400
        assert error_message(resp) == "Invalid bug ID"
        assert reaction_route == [reaction]
        assert db.count(table) == 0

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    @pytest.mark.parametrize("bug_id", ["0", str(2**53 - 1), str(2**53), "9" * 20, "9" * 5000])
    async def test_out_of_range_bug_id_returns_400(self, db, reaction, table, state, count, bug_id, method):
        resp = await call(method, bug_id, reaction, user_id=1)

        assert resp.status == 400
        assert error_message(resp) == "Invalid bug ID"

    async def test_largest_bindable_bug_id_is_looked_up(self, db, reaction, table, state, count):
        resp = await call("POST", 2**53 - 2, reaction, user_id=1)

        assert resp.status == 404
        assert error_message(resp) == "Bug not found"

    async def test_get_bug_with_missing_table_returns_503(self, db, reaction, table, state, count):
        db.conn.execute(f"DROP TABLE {table}")
        resp = await bugs_handler.handle_bugs(Request("GET"), Env(), {"id": "10"}, {}, "/bugs/10")

        assert resp.status == 503
        assert table not in error_message(resp)

    async def test_status_comes_from_the_insert_itself(self, db, reaction, table, state, count):
        # Another request adds the same row just before this one inserts: only one gets 201.
        db.before_insert = lambda: db.conn.execute(
            f"INSERT INTO {table} (user_id, bug_id) VALUES (1, 10)"
        )
        resp = await call("POST", 10, reaction, user_id=1)

        assert resp.status == 200
        assert body(resp)["data"] == {"bug_id": 10, state: True, count: 1}
        assert db.count(table) == 1

    async def test_v2_path_works(self, db, reaction, table, state, count):
        resp = await call("POST", 10, reaction, user_id=1, prefix="/v2")

        assert resp.status == 201
        assert body(resp)["data"][state] is True

    async def test_unknown_user_is_rejected(self, db, reaction, table, state, count):
        resp = await call("POST", 10, reaction, user_id=99)

        assert resp.status == 401
        assert error_message(resp) == "Authentication required"
        assert db.count(table) == 0

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    async def test_inactive_user_is_rejected(self, db, reaction, table, state, count, method):
        db.conn.execute(f"INSERT INTO {table} (user_id, bug_id) VALUES (1, 10)")
        db.conn.execute("UPDATE users SET is_active = 0 WHERE id = 1")
        resp = await call(method, 10, reaction, user_id=1)

        assert resp.status == 401
        assert error_message(resp) == "Authentication required"
        assert db.count(table) == 1

    @pytest.mark.parametrize("method", ["POST", "DELETE"])
    async def test_hidden_bug_returns_404(self, db, reaction, table, state, count, method):
        db.conn.execute(f"INSERT INTO {table} (user_id, bug_id) VALUES (2, 10)")
        db.conn.execute("UPDATE bugs SET is_hidden = 1 WHERE id = 10")
        resp = await call(method, 10, reaction, user_id=2)

        assert resp.status == 404
        assert error_message(resp) == "Bug not found"
        assert db.count(table) == 1

    @pytest.mark.parametrize("method", ["GET", "PATCH"])
    async def test_other_methods_return_405(self, db, reaction_route, reaction, table, state, count, method):
        db.conn.execute(f"INSERT INTO {table} (user_id, bug_id) VALUES (1, 10)")
        resp = await call(method, 10, reaction, user_id=1)

        assert resp.status == 405
        assert error_message(resp) == "Method Not Allowed"
        assert resp.headers["Allow"] == "POST, DELETE"
        assert reaction_route == []
        assert db.count(table) == 1

    async def test_success_responses_carry_cors_headers(self, db, reaction, table, state, count):
        responses = [
            await call("POST", 10, reaction, user_id=1),
            await call("POST", 10, reaction, user_id=1),
            await call("DELETE", 10, reaction, user_id=1),
        ]

        assert [resp.status for resp in responses] == [201, 200, 200]
        for resp in responses:
            assert cors_headers().items() <= resp.headers.items()

    async def test_missing_table_returns_503(self, db, reaction, table, state, count):
        db.conn.execute(f"DROP TABLE {table}")
        resp = await call("POST", 10, reaction, user_id=1)

        assert resp.status == 503


async def test_adding_and_removing_in_a_burst_is_rate_limited(db):
    allowed = bugs_handler._REACTION_MAX_REQUESTS
    responses = [
        await call("DELETE" if i % 2 else "POST", 10, "upvote", user_id=1) for i in range(60)
    ]

    assert [resp.status for resp in responses[allowed:]] == [429] * (60 - allowed)
    assert all(resp.status in (200, 201) for resp in responses[:allowed])
    assert error_message(responses[-1]) == "Too many requests. Please try again later."


async def test_rate_limit_is_shared_by_upvote_and_flag_but_not_by_users(db, monkeypatch):
    monkeypatch.setattr(bugs_handler, "_REACTION_MAX_REQUESTS", 2)
    await call("POST", 10, "upvote", user_id=1)
    await call("POST", 10, "flag", user_id=1)

    # The refused request must not remove the existing upvote.
    assert (await call("DELETE", 10, "upvote", user_id=1)).status == 429
    assert db.count("user_bug_upvotes") == 1
    assert (await call("POST", 10, "upvote", user_id=2)).status == 201


async def test_rate_limit_resets_after_the_window(db, monkeypatch):
    monkeypatch.setattr(bugs_handler, "_REACTION_MAX_REQUESTS", 1)
    now = [1000.0]
    monkeypatch.setattr("libs.rate_limit.time.time", lambda: now[0])
    assert (await call("POST", 10, "upvote", user_id=1)).status == 201
    assert (await call("DELETE", 10, "upvote", user_id=1)).status == 429

    now[0] += bugs_handler._RATE_LIMIT_WINDOW_SECONDS + 1
    assert (await call("DELETE", 10, "upvote", user_id=1)).status == 200


async def test_upvote_and_flag_are_independent(db):
    await call("POST", 10, "upvote", user_id=1)

    assert db.count("user_bug_upvotes") == 1
    assert db.count("user_bug_flags") == 0


async def test_get_bug_includes_upvote_and_flag_counts(db):
    await call("POST", 10, "upvote", user_id=1)
    await call("POST", 10, "upvote", user_id=2)
    await call("POST", 10, "flag", user_id=3)

    resp = await bugs_handler.handle_bugs(Request("GET"), Env(), {"id": "10"}, {}, "/bugs/10")

    assert resp.status == 200
    assert resp.data["data"]["upvotes"] == 2
    assert resp.data["data"]["flags"] == 1


async def test_get_bug_counts_are_zero_without_reactions(db):
    resp = await bugs_handler.handle_bugs(Request("GET"), Env(), {"id": "10"}, {}, "/bugs/10")

    assert resp.data["data"]["upvotes"] == 0
    assert resp.data["data"]["flags"] == 0
