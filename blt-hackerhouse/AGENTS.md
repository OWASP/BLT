# BLT-Hackerhouse agent notes

Adds to the root [AGENTS.md](../AGENTS.md) for this folder; it never loosens the root rules or
AI_POLICY.md. Read README.md first: it documents the sources, the forge poller and the deploy steps.

## Map

- `backend/src/worker.py` is the Worker entrypoint (`wrangler.jsonc` `main`); `backend/src/app.py` is the
  FastAPI app it serves through the ASGI adapter (Python on Pyodide).
- `backend/src/ingestion/forge_poller.py` polls git.owaspblt.org; `normalization/` turns every source
  into the internal event model; `identity/` resolves contributors across platforms;
  `pipeline/` is the queue consumer; `broadcast/` is the Durable Object WebSocket hub.
- `backend/migrations/` holds the D1 schema. `UI/` is static HTML served as Worker assets.

## Rules that are easy to miss

- The free plan allows 50 subrequests per invocation; the poller stops at 40 forge requests and
  resumes on the next run. Keep new forge reads inside that budget and keep idle runs write-free.
- Every event needs a stable `dedup_key`; the consumer relies on `INSERT OR IGNORE` for idempotency.
- Migrations: add a new numbered file, never edit an applied one. `deploy.yml` does not apply
  migrations, so say in the PR that `npx wrangler d1 migrations apply hackerhouse --remote` is needed.
- The UI renders contributor names and comment text from the forge: escape them
  (`backend/tests/test_ui_escaping.py` covers this; extend it when you add a rendered field).
- `GITLAB_WEBHOOK_SECRET`, `WEBSOCKET_AUTH_TOKEN`, `CRON_SECRET` and `BLT_API_KEY` are Worker secrets;
  never put real values in `wrangler.jsonc`, tests or docs.

## Tests

```bash
scripts/ci/test.sh blt-hackerhouse      # from the repository root, as CI runs it
uv run pytest backend/tests/unit -v     # inside this folder, with uv
```
