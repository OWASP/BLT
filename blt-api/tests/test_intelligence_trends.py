"""Unit tests for public threat intelligence trends handler (src/handlers/intelligence.py)."""

import json
import logging
from types import SimpleNamespace

import pytest

from handlers import intelligence as intelligence_handler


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

    async def first(self):
        self._db.queries.append((self._sql, self._params))
        if self._db.fail_query:
            raise RuntimeError("secret sqlite summary query error")
        return {
            "total_public_bugs": 42,
            "recent_reports": 12,
            "verified_bugs": 18,
            "cve_tagged_bugs": 4,
            "affected_domains": 7,
        }

    async def all(self):
        self._db.queries.append((self._sql, self._params))
        if self._db.fail_query:
            raise RuntimeError("secret sqlite trends query error")
        if "GROUP BY COALESCE(NULLIF(TRIM(b.status)" in self._sql:
            return SimpleNamespace(
                results=[
                    {"status": "open", "count": 9},
                    {"status": "closed", "count": 3},
                ]
            )
        if "INNER JOIN domains d" in self._sql:
            return SimpleNamespace(
                results=[
                    {
                        "id": 1,
                        "name": "Example Corp",
                        "url": "https://example.com",
                        "report_count": 6,
                        "verified_count": 4,
                    }
                ]
            )
        if "b.cve_id IS NOT NULL" in self._sql:
            return SimpleNamespace(
                results=[
                    {
                        "id": 101,
                        "cve_id": "CVE-2026-1234",
                        "cve_score": "8.8",
                        "status": "open",
                        "domain_name": "Example Corp",
                        "created": "2026-12-20 12:00:00",
                    }
                ]
            )
        if "SUBSTR(b.created, 1, 10)" in self._sql:
            return SimpleNamespace(
                results=[
                    {"date": "2026-12-20", "count": 5},
                    {"date": "2026-12-21", "count": 7},
                ]
            )
        return SimpleNamespace(results=[])


class _RecordingDB:
    def __init__(self, fail_query=False):
        self.fail_query = fail_query
        self.queries = []

    def prepare(self, sql):
        return _RecordingStatement(self, sql)


@pytest.mark.asyncio
async def test_intelligence_trends_success(monkeypatch):
    db = _RecordingDB()

    async def _fake_get_db_safe(_env):
        return db

    monkeypatch.setattr(intelligence_handler, "get_db_safe", _fake_get_db_safe)

    response = await intelligence_handler.handle_intelligence(
        _MockRequest("GET"),
        _MockEnv(),
        {},
        {"window": "7d", "limit": "5"},
        "/v2/intelligence/trends",
    )

    assert response.status == 200
    assert response.headers["Cache-Control"] == "public, max-age=60"
    assert response.headers["Access-Control-Allow-Origin"] == "*"

    body = json.loads(response.body)
    assert body["success"] is True
    data = body["data"]
    assert data["window"] == "7d"
    assert data["window_days"] == 7
    assert data["limit"] == 5
    assert data["summary"]["total_public_bugs"] == 42
    assert data["summary"]["recent_reports"] == 12
    assert data["by_status"] == [{"status": "open", "count": 9}, {"status": "closed", "count": 3}]
    assert data["top_domains"][0]["name"] == "Example Corp"
    assert data["recent_cves"][0]["cve_id"] == "CVE-2026-1234"
    assert data["daily_trends"] == [
        {"date": "2026-12-20", "count": 5},
        {"date": "2026-12-21", "count": 7},
    ]

    assert len(db.queries) == 5
    for sql, _params in db.queries:
        assert "COALESCE(b.is_hidden, 0) = 0" in sql
        assert "reporter_ip_address" not in sql


@pytest.mark.asyncio
async def test_intelligence_trends_defaults(monkeypatch):
    db = _RecordingDB()

    async def _fake_get_db_safe(_env):
        return db

    monkeypatch.setattr(intelligence_handler, "get_db_safe", _fake_get_db_safe)

    response = await intelligence_handler.handle_intelligence(
        _MockRequest("GET"),
        _MockEnv(),
        {},
        {},
        "/intelligence/trends",
    )

    assert response.status == 200
    body = json.loads(response.body)
    assert body["data"]["window"] == "30d"
    assert body["data"]["window_days"] == 30
    assert body["data"]["limit"] == 10


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query_params",
    [
        {"window": "1y"},
        {"window": "invalid"},
        {"limit": "0"},
        {"limit": "21"},
        {"limit": "abc"},
    ],
)
async def test_intelligence_trends_invalid_params_return_400(query_params):
    response = await intelligence_handler.handle_intelligence(
        _MockRequest("GET"),
        _MockEnv(),
        {},
        query_params,
        "/v2/intelligence/trends",
    )
    assert response.status == 400


@pytest.mark.asyncio
async def test_intelligence_trends_rejects_non_get():
    response = await intelligence_handler.handle_intelligence(
        _MockRequest("POST"),
        _MockEnv(),
        {},
        {},
        "/v2/intelligence/trends",
    )
    assert response.status == 405
    assert response.headers["Allow"] == "GET"


@pytest.mark.asyncio
async def test_intelligence_trends_redacts_internal_errors(monkeypatch, caplog):
    db = _RecordingDB(fail_query=True)

    async def _fake_get_db_safe(_env):
        return db

    monkeypatch.setattr(intelligence_handler, "get_db_safe", _fake_get_db_safe)

    with caplog.at_level(logging.ERROR):
        response = await intelligence_handler.handle_intelligence(
            _MockRequest("GET"),
            _MockEnv(),
            {},
            {},
            "/v2/intelligence/trends",
        )

    assert response.status == 500
    body = json.loads(response.body)
    assert body["error"] is True
    assert body["message"] == "An internal error occurred"
    assert "secret sqlite" not in response.body
    assert "Error fetching threat intelligence trends" in caplog.text
