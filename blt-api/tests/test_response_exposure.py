"""Public endpoints return public user fields only, and no exception text."""

import json
import sqlite3
from types import SimpleNamespace

import pytest

from handlers import bugs, domains, stats, users
from router import Router

COLUMNS = (
    "id", "username_encrypted", "username_hash", "password", "email_encrypted", "email_hash",
    "email_verified_at", "description_encrypted", "user_avatar_encrypted", "signup_ip_encrypted",
    "signup_ip_hash", "signup_ua_encrypted", "is_active", "is_staff", "is_superuser", "last_login",
    "date_joined", "winnings", "total_score", "some_future_column",
)
PUBLIC = {"id", "username", "user_avatar", "description", "total_score", "winnings", "date_joined", "is_active"}


class SqliteD1:
    """The part of the D1 API the ORM uses, on an in-memory database."""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(f"CREATE TABLE users ({', '.join(COLUMNS)})")
        self.conn.execute("CREATE TABLE bugs (user, verified, status)")
        self.conn.execute("CREATE TABLE domains (user)")
        self.conn.execute("CREATE TABLE user_follows (follower_id, following_id)")
        for user_id, active in ((5, 1), (9, 0)):
            row = {c: f"private-{c}" for c in COLUMNS}
            row.update(id=user_id, is_active=active, total_score=3, winnings=0, date_joined="2026-01-01")
            self.conn.execute(f"INSERT INTO users VALUES ({', '.join('?' * len(COLUMNS))})", list(row.values()))

    def prepare(self, sql):
        return Statement(self.conn, sql)


class Statement:
    def __init__(self, conn, sql, params=()):
        self.conn, self.sql, self.params = conn, sql, params

    def bind(self, *params):
        return Statement(self.conn, self.sql, params)

    def rows(self):
        return [dict(r) for r in self.conn.execute(self.sql, self.params)]

    async def first(self):
        return next(iter(self.rows()), None)

    async def all(self):
        return SimpleNamespace(results=self.rows())


def body_of(response):
    body = getattr(response, "body", response)
    return body if isinstance(body, dict) else json.loads(body)


@pytest.fixture
def user_request(monkeypatch):
    db = SqliteD1()

    async def get_db(_env):
        return db

    monkeypatch.setattr(users, "get_db_safe", get_db)
    monkeypatch.setattr(users, "decrypt_sensitive", lambda value, _env: f"decrypted {value}")

    async def call(path, **path_params):
        return await users.handle_users(SimpleNamespace(method="GET"), None, path_params, {}, path)

    return call


@pytest.mark.asyncio
@pytest.mark.parametrize("suffix", ["", "/profile"])
async def test_single_user_returns_public_fields_only(user_request, suffix):
    response = await user_request(f"/users/5{suffix}", id="5")
    data = body_of(response)["data"]
    data.pop("stats", None)
    assert set(data) == PUBLIC
    assert data["username"] == "decrypted private-username_encrypted"


@pytest.mark.asyncio
@pytest.mark.parametrize("suffix", ["", "/profile"])
async def test_inactive_user_is_not_found(user_request, suffix):
    response = await user_request(f"/users/9{suffix}", id="9")
    assert response.status == 404
    assert "private" not in json.dumps(body_of(response))


@pytest.mark.asyncio
async def test_user_list_matches_the_single_user_view(user_request):
    data = body_of(await user_request("/users"))["data"]
    assert [set(user) for user in data] == [PUBLIC]


@pytest.mark.asyncio
async def test_router_hides_exception_text():
    async def boom(**_):
        raise Exception("secret detail")

    router = Router()
    router.add_route("GET", "/boom", boom)
    response = await router.handle(SimpleNamespace(method="GET", url="https://api.example/boom"), None)
    assert response.status == 500
    assert "secret detail" not in json.dumps(body_of(response))


class BrokenDB:
    def prepare(self, _sql):
        raise Exception("secret detail")


@pytest.mark.asyncio
@pytest.mark.parametrize("database_up", [True, False])
@pytest.mark.parametrize(
    "module, handler, path, params",
    [
        (domains, "handle_domains", "/domains", {}),
        (domains, "handle_domains", "/domains/1", {"id": "1"}),
        (domains, "handle_domains", "/domains/1/tags", {"id": "1"}),
        (stats, "handle_stats", "/stats", {}),
        (bugs, "handle_bugs", "/bugs", {}),
        *[(users, "handle_users", f"/users/1{s}", {"id": "1"})
          for s in ("", "/profile", "/bugs", "/domains", "/followers", "/following")],
    ],
)
async def test_handlers_hide_database_errors(monkeypatch, module, handler, path, params, database_up):
    async def get_db(_env):
        if database_up:
            return BrokenDB()
        raise Exception("secret detail")

    monkeypatch.setattr(module, "get_db_safe", get_db)
    request = SimpleNamespace(method="GET", url=f"https://api.example{path}", headers={})
    response = await getattr(module, handler)(
        request=request, env=None, path_params=params, query_params={}, path=path
    )
    assert response.status in (500, 503)
    assert "secret detail" not in json.dumps(body_of(response))
