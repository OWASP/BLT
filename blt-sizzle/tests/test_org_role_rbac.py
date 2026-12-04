"""Behavioral RBAC tests for POST /api/orgs/<slug>/members/<user_id>/role."""
import importlib.util
import json
import sqlite3
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
WORKERS = ROOT / "workers"
MIGRATIONS = ROOT / "migrations"


class _Response:
    def __init__(self, body, init=None):
        self.body = body
        self.status = (init or {}).get("status", 200)
        self.headers = (init or {}).get("headers", {})

    @classmethod
    def new(cls, body=None, init=None):
        return cls(body, init)

    def json(self):
        return json.loads(self.body)


def _load_main():
    js = types.ModuleType("js")
    for name in ("Request", "Headers", "crypto", "TextEncoder", "TextDecoder", "URL", "fetch", "Date"):
        setattr(js, name, MagicMock())
    js.Response = _Response
    js.Object = types.SimpleNamespace(fromEntries=dict)
    ffi = types.ModuleType("pyodide.ffi")
    ffi.to_js = lambda value, **_kw: value
    pyodide = types.ModuleType("pyodide")
    pyodide.ffi = ffi
    stubs = {"js": js, "pyodide": pyodide, "pyodide.ffi": ffi}
    with patch.dict(sys.modules, stubs), patch.object(sys, "path", [str(WORKERS)] + sys.path):
        spec = importlib.util.spec_from_file_location("sizzle_main_rbac", WORKERS / "main.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


main = _load_main()


def _run_coro(coro):
    """Drive pure async/await coroutines without requiring loopback sockets."""
    try:
        while True:
            coro.send(None)
    except StopIteration as stop:
        return stop.value


class _RowProxy(dict):
    def to_py(self):
        return dict(self)


class _BoundStatement:
    def __init__(self, db, sql, params=()):
        self.db = db
        self.conn = db.conn
        self.sql = sql
        self.params = params

    def bind(self, *params):
        return _BoundStatement(self.db, self.sql, params)

    async def first(self):
        cur = self.conn.execute(self.sql, self.params)
        row = cur.fetchone()
        return _RowProxy(row) if row is not None else None

    async def all(self):
        cur = self.conn.execute(self.sql, self.params)
        return _RowProxy({"results": [_RowProxy(r) for r in cur.fetchall()]})

    async def run(self):
        if self.db.on_before_role_update and self.sql.lstrip().startswith("UPDATE user_organizations"):
            cb = self.db.on_before_role_update
            self.db.on_before_role_update = None
            cb()
        cur = self.conn.execute(self.sql, self.params)
        self.conn.commit()
        return _RowProxy({"meta": {"changes": cur.rowcount}})


class _SqliteD1:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.on_before_role_update = None
        for path in sorted(MIGRATIONS.glob("*.sql")):
            self.conn.executescript(path.read_text(encoding="utf-8"))

    def prepare(self, sql):
        return _BoundStatement(self, sql)


class _Headers(dict):
    def get(self, key, default=None):
        return super().get(key, default)


def _request(body, session_token=None):
    headers = _Headers()
    if session_token:
        headers["Cookie"] = f"sizzle_session={session_token}"
    return types.SimpleNamespace(
        method="POST",
        url="https://sizzle.example/api/orgs/owasp/members/target/role",
        headers=headers,
        json=AsyncMock(return_value=body),
    )


class TestOrgRoleRBAC(unittest.TestCase):
    def setUp(self):
        self.db = _SqliteD1()
        self.env = types.SimpleNamespace(sizzle_db=self.db, SESSION_SECRET="test-secret")
        conn = self.db.conn
        conn.execute(
            "INSERT INTO organizations (id, github_org_name, name, slug) VALUES (1, 'owasp', 'OWASP', 'owasp')"
        )
        for uid, token in [
            ("owner1", "tok_owner1"),
            ("owner2", "tok_owner2"),
            ("admin1", "tok_admin1"),
            ("member1", "tok_member1"),
            ("pending1", "tok_pending1"),
        ]:
            conn.execute(
                "INSERT INTO users (user_id, email, email_verified, status) VALUES (?, ?, 1, 'active')",
                (uid, f"{uid}@example.com"),
            )
            conn.execute(
                "INSERT INTO sessions (session_token, user_id, expires_at) VALUES (?, ?, '2099-01-01 00:00:00')",
                (token, uid),
            )
        conn.executemany(
            "INSERT INTO user_organizations (user_id, org_id, status, role) VALUES (?, 1, ?, ?)",
            [
                ("owner1", "approved", "owner"),
                ("owner2", "approved", "owner"),
                ("admin1", "approved", "admin"),
                ("member1", "approved", "member"),
                ("pending1", "pending", "member"),
            ],
        )
        conn.commit()

    def tearDown(self):
        self.db.conn.close()

    def _call(self, target_user_id, payload, token):
        return _run_coro(
            main.handle_update_org_member_role(
                _request(payload, session_token=token),
                self.env,
                "owasp",
                target_user_id,
            )
        )

    def _role_of(self, user_id):
        row = self.db.conn.execute(
            "SELECT role FROM user_organizations WHERE org_id = 1 AND user_id = ?",
            (user_id,),
        ).fetchone()
        return row["role"] if row else None

    def test_unauthenticated_and_member_rejected(self):
        resp_anon = self._call("member1", {"role": "admin"}, token=None)
        self.assertEqual(resp_anon.status, 401)

        resp_member = self._call("member1", {"role": "admin"}, token="tok_member1")
        self.assertEqual(resp_member.status, 403)
        self.assertEqual(self._role_of("member1"), "member")

    def test_admin_cannot_promote_self_or_member_to_owner(self):
        resp_self = self._call("admin1", {"role": "owner"}, token="tok_admin1")
        self.assertEqual(resp_self.status, 403)
        self.assertEqual(self._role_of("admin1"), "admin")

        resp_other = self._call("member1", {"role": "owner"}, token="tok_admin1")
        self.assertEqual(resp_other.status, 403)
        self.assertEqual(self._role_of("member1"), "member")

    def test_admin_cannot_demote_existing_owner_even_with_multiple_owners(self):
        resp = self._call("owner2", {"role": "member"}, token="tok_admin1")
        self.assertEqual(resp.status, 403)
        self.assertEqual(self._role_of("owner2"), "owner")

    def test_owner_can_promote_and_demote_owners_but_not_last_owner(self):
        resp_promote = self._call("member1", {"role": "owner"}, token="tok_owner1")
        self.assertEqual(resp_promote.status, 200)
        self.assertEqual(self._role_of("member1"), "owner")

        # Demote owner2 and member1, leaving owner1 as the sole owner
        self.assertEqual(self._call("owner2", {"role": "admin"}, token="tok_owner1").status, 200)
        self.assertEqual(self._call("member1", {"role": "member"}, token="tok_owner1").status, 200)

        resp_last = self._call("owner1", {"role": "admin"}, token="tok_owner1")
        self.assertEqual(resp_last.status, 400)
        self.assertIn("last owner", resp_last.json()["error"].lower())
        self.assertEqual(self._role_of("owner1"), "owner")

    def test_pending_or_missing_target_returns_404(self):
        resp_pending = self._call("pending1", {"role": "admin"}, token="tok_owner1")
        self.assertEqual(resp_pending.status, 404)

        resp_missing = self._call("nobody", {"role": "admin"}, token="tok_owner1")
        self.assertEqual(resp_missing.status, 404)

    def test_concurrent_owner_promotion_blocks_stale_admin_demotion(self):
        # Admin passes pre-checks while member1 is still 'member'; owner1 promotes member1 -> 'owner'
        # right before admin1's guarded UPDATE runs.
        def promote_target():
            resp_owner = self._call("member1", {"role": "owner"}, token="tok_owner1")
            self.assertEqual(resp_owner.status, 200)

        self.db.on_before_role_update = promote_target
        resp_admin = self._call("member1", {"role": "member"}, token="tok_admin1")
        self.assertEqual(resp_admin.status, 403)
        self.assertEqual(self._role_of("member1"), "owner")

    def test_concurrent_caller_demotion_blocks_stale_role_update(self):
        # admin1 passes pre-checks, gets demoted to 'member' by owner1 before UPDATE runs.
        def demote_caller():
            resp_owner = self._call("admin1", {"role": "member"}, token="tok_owner1")
            self.assertEqual(resp_owner.status, 200)

        self.db.on_before_role_update = demote_caller
        resp_admin = self._call("member1", {"role": "admin"}, token="tok_admin1")
        self.assertEqual(resp_admin.status, 403)
        self.assertEqual(self._role_of("member1"), "member")

    def test_concurrent_last_owner_demotion_cannot_leave_zero_owners(self):
        # owner1 tries to demote self while owner2 concurrently demotes owner2 -> 'admin'.
        def demote_other_owner():
            resp_o2 = self._call("owner2", {"role": "admin"}, token="tok_owner2")
            self.assertEqual(resp_o2.status, 200)

        self.db.on_before_role_update = demote_other_owner
        resp_o1 = self._call("owner1", {"role": "admin"}, token="tok_owner1")
        self.assertEqual(resp_o1.status, 400)
        self.assertIn("last owner", resp_o1.json()["error"].lower())
        self.assertEqual(self._role_of("owner1"), "owner")
        self.assertEqual(self._role_of("owner2"), "admin")


if __name__ == "__main__":
    unittest.main(verbosity=2)
