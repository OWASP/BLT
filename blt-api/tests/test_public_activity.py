"""Unit tests for public activity feed handler (src/handlers/activity.py)."""

import json
import logging
from types import SimpleNamespace

import pytest

from handlers import activity as activity_handler


class _MockRequest:
    def __init__(self, method="GET"):
        self.method = method
        self.headers = {}


class _MockEnv:
    pass


class _RecordingStatement:
    def __init__(self, db, sql):
        self._db = db
        self._sql = sql
        self._params = ()

    def bind(self, *params):
        self._params = params
        return self

    async def all(self):
        self._db.queries.append((self._sql, self._params))
        if self._db.fail_query:
            raise RuntimeError("secret sqlite activity query error")
        if "FROM bugs" in self._sql:
            return SimpleNamespace(
                results=[
                    {
                        "id": 10,
                        "url": "https://example.com/a",
                        "description": "xss",
                        "status": "open",
                        "created": "2026-12-18T10:00:00Z",
                    },
                    {
                        "id": 11,
                        "url": "https://example.com/b",
                        "description": "sqli",
                        "status": "open",
                        "created": "2026-12-16T08:00:00Z",
                    },
                ]
            )
        if "FROM hunts" in self._sql:
            return SimpleNamespace(
                results=[
                    {
                        "id": 5,
                        "title": "Winter Hunt",
                        "created": "2026-12-19T01:00:00Z",
                    }
                ]
            )
        if "FROM projects" in self._sql:
            return SimpleNamespace(
                results=[
                    {
                        "id": 3,
                        "name": "BLT API",
                        "status": "active",
                        "created": "2026-12-17T12:00:00Z",
                    }
                ]
            )
        if "FROM organization" in self._sql:
            return SimpleNamespace(results=[])
        return SimpleNamespace(results=[])


class _FakeDB:
    def __init__(self, fail_query=False):
        self.fail_query = fail_query
        self.queries = []

    def prepare(self, sql):
        return _RecordingStatement(self, sql)


@pytest.mark.asyncio
async def test_activity_rejects_invalid_types_and_limit():
    resp_bad_type = await activity_handler.handle_activity(
        _MockRequest(), _MockEnv(), {}, {"types": "bugs,users"}, "/activity"
    )
    assert resp_bad_type.status == 400
    assert resp_bad_type.headers.get("Access-Control-Allow-Origin") == "*"

    resp_bad_limit = await activity_handler.handle_activity(
        _MockRequest(), _MockEnv(), {}, {"limit": "51"}, "/activity"
    )
    assert resp_bad_limit.status == 400

    resp_non_int = await activity_handler.handle_activity(
        _MockRequest(), _MockEnv(), {}, {"limit": "abc"}, "/activity"
    )
    assert resp_non_int.status == 400


@pytest.mark.asyncio
async def test_activity_merges_sorts_chronologically_and_limits(monkeypatch):
    fake_db = _FakeDB()

    async def _fake_get_db(_env):
        return fake_db

    monkeypatch.setattr(activity_handler, "get_db_safe", _fake_get_db)

    resp = await activity_handler.handle_activity(
        _MockRequest(), _MockEnv(), {}, {"limit": "3"}, "/v2/activity"
    )

    assert resp.status == 200
    assert resp.headers.get("Access-Control-Allow-Origin") == "*"
    payload = json.loads(resp.body)
    assert payload["success"] is True
    assert payload["returned"] == 3
    assert payload["limit"] == 3
    assert [item["type"] for item in payload["data"]] == ["hunt", "bug", "project"]
    assert payload["counts"] == {
        "bugs": 1,
        "hunts": 1,
        "projects": 1,
        "organizations": 0,
    }
    assert "COALESCE(is_hidden, 0) = 0" in fake_db.queries[0][0]
    assert "is_active = 1" in fake_db.queries[1][0]
    assert "COALESCE(status, 'active') = 'active'" in fake_db.queries[2][0]
    assert "is_active = 1" in fake_db.queries[3][0]


@pytest.mark.asyncio
async def test_activity_defaults_when_no_query_params(monkeypatch):
    fake_db = _FakeDB()

    async def _fake_get_db(_env):
        return fake_db

    monkeypatch.setattr(activity_handler, "get_db_safe", _fake_get_db)

    resp = await activity_handler.handle_activity(
        _MockRequest(), _MockEnv(), {}, {}, "/activity"
    )

    assert resp.status == 200
    payload = json.loads(resp.body)
    assert payload["limit"] == 20
    assert payload["types"] == ["bugs", "hunts", "projects", "organizations"]
    assert len(fake_db.queries) == 4
    assert all(params == (20,) for _, params in fake_db.queries)
    assert "COALESCE(status, 'active') = 'active'" in fake_db.queries[2][0]
    assert "is_active = 1" in fake_db.queries[3][0]


@pytest.mark.asyncio
async def test_activity_filters_selected_types(monkeypatch):
    fake_db = _FakeDB()

    async def _fake_get_db(_env):
        return fake_db

    monkeypatch.setattr(activity_handler, "get_db_safe", _fake_get_db)

    resp = await activity_handler.handle_activity(
        _MockRequest(),
        _MockEnv(),
        {},
        {"types": "projects,bugs,projects"},
        "/activity",
    )

    assert resp.status == 200
    payload = json.loads(resp.body)
    assert payload["types"] == ["projects", "bugs"]
    assert len(fake_db.queries) == 2


@pytest.mark.asyncio
async def test_activity_redacts_db_and_query_errors(monkeypatch, caplog):
    async def _failing_db(_env):
        raise RuntimeError("secret d1 connection string")

    monkeypatch.setattr(activity_handler, "get_db_safe", _failing_db)
    with caplog.at_level(logging.ERROR):
        resp_503 = await activity_handler.handle_activity(
            _MockRequest(), _MockEnv(), {}, {}, "/activity"
        )
    assert resp_503.status == 503
    assert resp_503.headers.get("Access-Control-Allow-Origin") == "*"
    assert "secret d1 connection string" not in resp_503.body
    assert "secret d1 connection string" in caplog.text

    caplog.clear()
    failing_db = _FakeDB(fail_query=True)

    async def _ok_db(_env):
        return failing_db

    monkeypatch.setattr(activity_handler, "get_db_safe", _ok_db)
    with caplog.at_level(logging.ERROR):
        resp_500 = await activity_handler.handle_activity(
            _MockRequest(), _MockEnv(), {}, {}, "/activity"
        )
    assert resp_500.status == 500
    assert resp_500.headers.get("Access-Control-Allow-Origin") == "*"
    assert "secret sqlite activity query error" not in resp_500.body
    assert "secret sqlite activity query error" in caplog.text
