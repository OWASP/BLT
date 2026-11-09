"""Behavioural tests for the org settings/remove handlers in workers/main.py (issue #232 follow-up).

These complement the source-text contract test: they load main.py and actually call the two
handlers against a fake D1, asserting the authorization decisions and the destructive-delete
behaviour rather than that a guard merely appears in the source.

main.py targets the Cloudflare Workers runtime (`from js import ...`), so it cannot be imported in
plain CPython without stubbing that module; the whole suite is contract-based for the same reason.
We stub `js` and `pyodide.ffi` (both unused on these code paths) so the handlers can run here.
"""
import asyncio
import os
import sys
import types
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
WORKERS = os.path.join(ROOT, "..", "workers")
if WORKERS not in sys.path:
    sys.path.insert(0, WORKERS)

# Stub the Workers-only modules before importing main.
if "js" not in sys.modules:
    _js = types.ModuleType("js")
    for _n in ["Response", "Request", "Headers", "crypto", "TextEncoder", "TextDecoder",
               "URL", "fetch", "Object"]:
        setattr(_js, _n, type(_n, (), {}))
    sys.modules["js"] = _js
if "pyodide" not in sys.modules:
    _ffi = types.ModuleType("pyodide.ffi")
    _ffi.to_js = lambda x, **k: x  # identity: the handler passes a list of prepared statements
    _pyo = types.ModuleType("pyodide")
    _pyo.ffi = _ffi
    sys.modules["pyodide"] = _pyo
    sys.modules["pyodide.ffi"] = _ffi

try:
    import main  # noqa: E402
    IMPORT_ERROR = None
except Exception as e:  # pragma: no cover - only if the runtime stub is insufficient
    main = None
    IMPORT_ERROR = e


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class FakeStmt:
    def __init__(self, db, sql):
        self.db, self.sql, self.args = db, sql, ()

    def bind(self, *args):
        self.args = args
        return self

    async def first(self):
        self.db.calls.append(("first", self.sql))
        return self.db.first_row

    async def run(self):
        self.db.calls.append(("run", self.sql))
        return {"changes": 1}


class FakeDB:
    """Minimal D1 stand-in: records every statement run and every batch."""
    def __init__(self, first_row=None, batch_results=None):
        self.first_row = first_row
        self.batch_results = batch_results if batch_results is not None else []
        self.calls = []
        self.batches = []

    def prepare(self, sql):
        return FakeStmt(self, sql)

    async def batch(self, stmts):
        self.batches.append(list(stmts))
        return list(self.batch_results)


def env_with(db):
    return types.SimpleNamespace(sizzle_db=db)


@unittest.skipUnless(main is not None, f"main.py could not be imported in this runtime: {IMPORT_ERROR}")
class OrgHandlerBehaviourTest(unittest.TestCase):
    def setUp(self):
        # Capture responses as plain sentinels so we don't depend on the js.Response shape.
        self._saved = {k: getattr(main, k) for k in
                       ("require_org_admin", "safe_request_json", "json_error", "json_response",
                        "get_org_by_slug", "org_row_to_api")}
        main.json_error = lambda msg, code: ("error", code, msg)
        main.json_response = lambda data: ("ok", data)
        main.get_org_by_slug = self._async_return({"id": 5, "slug": "acme", "name": "Acme"})
        main.org_row_to_api = lambda row: row

    def tearDown(self):
        for k, v in self._saved.items():
            setattr(main, k, v)

    @staticmethod
    def _async_return(value):
        async def _f(*a, **k):
            return value
        return _f

    def _admin_ok(self, org=None):
        org = org or {"id": 5, "slug": "acme"}
        main.require_org_admin = self._async_return((1, org, None))

    def _admin_denied(self):
        main.require_org_admin = self._async_return((None, None, ("error", 403, "Admin access required")))

    # --- settings ---------------------------------------------------------

    def test_settings_non_admin_gets_403_and_touches_nothing(self):
        self._admin_denied()
        db = FakeDB()
        main.safe_request_json = self._async_return({"name": "New"})
        result = run(main.handle_update_org_settings(object(), env_with(db), "acme"))
        self.assertEqual(result, ("error", 403, "Admin access required"))
        self.assertEqual(db.calls, [])  # no write attempted

    def test_settings_rejects_non_boolean_checkin_enabled(self):
        self._admin_ok()
        db = FakeDB()
        main.safe_request_json = self._async_return({"checkinEnabled": "false"})
        result = run(main.handle_update_org_settings(object(), env_with(db), "acme"))
        self.assertEqual((result[0], result[1]), ("error", 400))
        self.assertEqual(db.calls, [])  # "false" did not become 1 and hit the DB

    def test_settings_rejects_non_string_description(self):
        self._admin_ok()
        db = FakeDB()
        main.safe_request_json = self._async_return({"description": ["not", "a", "string"]})
        result = run(main.handle_update_org_settings(object(), env_with(db), "acme"))
        self.assertEqual((result[0], result[1]), ("error", 400))

    def test_settings_rejects_overlong_description(self):
        self._admin_ok()
        db = FakeDB()
        main.safe_request_json = self._async_return({"description": "x" * 501})
        result = run(main.handle_update_org_settings(object(), env_with(db), "acme"))
        self.assertEqual((result[0], result[1]), ("error", 400))

    # --- remove -----------------------------------------------------------

    def test_remove_by_admin_who_is_not_owner_gets_403_and_deletes_nothing(self):
        self._admin_ok()
        db = FakeDB(first_row={"role": "admin"})  # passes require_org_admin, but not an owner
        result = run(main.handle_remove_org(object(), env_with(db), "acme"))
        self.assertEqual(result, ("error", 403, "Only an owner can remove the organization"))
        self.assertEqual(db.batches, [])  # nothing deleted

    def test_remove_by_owner_deletes_atomically_in_one_batch(self):
        self._admin_ok()
        db = FakeDB(first_row={"role": "owner"},
                    batch_results=[{"changes": 0}, {"changes": 2}, {"changes": 1}])
        result = run(main.handle_remove_org(object(), env_with(db), "acme"))
        self.assertEqual(result, ("ok", {"success": True}))
        # All three statements went through a single batch (one transaction), not separate runs.
        self.assertEqual(len(db.batches), 1)
        self.assertEqual(len(db.batches[0]), 3)
        self.assertNotIn("run", [c[0] for c in db.calls])

    def test_remove_missing_org_returns_404(self):
        self._admin_ok()
        db = FakeDB(first_row={"role": "owner"},
                    batch_results=[{"changes": 0}, {"changes": 0}, {"changes": 0}])
        result = run(main.handle_remove_org(object(), env_with(db), "acme"))
        self.assertEqual((result[0], result[1]), ("error", 404))


if __name__ == "__main__":
    unittest.main()
