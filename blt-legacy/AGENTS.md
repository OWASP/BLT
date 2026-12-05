# BLT (legacy Django app) agent notes

Adds to the root [AGENTS.md](../AGENTS.md) for this folder; it never loosens the root rules or
AI_POLICY.md. The detailed guide is [.github/copilot-instructions.md](.github/copilot-instructions.md)
(written for Copilot, but it applies to any agent); the points below are the ones that differ from
the rest of the monorepo.

- This is a Django 5 app on PostgreSQL and Redis, not a Cloudflare Worker. Dependencies go through
  `uv` (`uv sync --locked`), never `pip install`.
- Run `pre-commit run --all-files` before handing a change over (Black, isort, ruff, djLint); run it
  twice if the first run fixes files.
- JavaScript and CSS live in separate static files, not inline in templates; after changing them run
  `python manage.py collectstatic`.
- Model changes need a migration (`python manage.py makemigrations`) committed with the change.
- The suite is heavy and needs xvfb, Chromium and libmemcached, so the forge runner skips it. Run it
  locally with `scripts/ci/test.sh blt-legacy` and say in the PR which tests you ran.
