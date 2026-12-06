# Contributing to BLT-Cron

Thank you for contributing to **BLT-Cron**, the central scheduler worker for OWASP BLT.

Before contributing, please review the root [CONTRIBUTING.md](../CONTRIBUTING.md) and [AI_POLICY.md](../AI_POLICY.md).

---

## Getting Started

1. **Prerequisites:**
   - Node.js 18+ (Node 22+ recommended)
   - npm

2. **Install dependencies:**
   ```bash
   cd blt-cron
   npm install
   ```

3. **Run tests:**
   ```bash
   npm test
   ```
   Or from the monorepo root:
   ```bash
   scripts/ci/test.sh blt-cron
   ```

---

## Adding or Updating a Scheduled Job

1. **Target Worker:** Ensure the target worker handles `POST /__scheduled` with authentication using `X-BLT-Cron-Secret`.
2. **Service Binding:** Add a `[[services]]` binding in `blt-cron/wrangler.toml` pointing to the target worker service.
3. **Register Job:** Add the job entry in `blt-cron/src/jobs.js` specifying `name`, `binding`, `cron`, and optional `task`.
4. **Verification:** Run `npm test` to ensure all cron expressions parse, bindings exist in `wrangler.toml`, and fetch endpoints pass all test assertions.

---

## Pull Request Guidelines

1. **Branch naming:** Use the repository convention `blt-cron/<change>` (e.g., `blt-cron/fix-schedule`).
2. **Keep commits focused:** Write clear commit messages explaining what was changed.
3. **Follow AI Policy:** If using AI assistants, ensure compliance with [AI_POLICY.md](../AI_POLICY.md) (include the required trailer).
4. **Open PR:** Submit your pull request to `main` on [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT).
