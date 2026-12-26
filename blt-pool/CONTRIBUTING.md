# Contributing to BLT-Pool

Thank you for contributing to **BLT-Pool**. Before opening a pull request, please read the repository-wide [Contributing Guide](../CONTRIBUTING.md) and [AI Policy](../AI_POLICY.md).

## Local Setup

### Prerequisites

- Python 3 (for running the Worker test suite)
- Node.js (for Wrangler and the forge `/mentor` tests)
- A [Cloudflare Workers](https://workers.cloudflare.com/) account and GitHub App installation (for running the Worker locally)

### Configure and Run Locally

From the `blt-pool/` directory:

1. Copy the example environment file and fill in the required values (see [README.md](README.md#local-configuration)):

   ```bash
   cp .dev.vars.example .dev.vars
   ```

2. Apply pending D1 migrations to the local database:

   ```bash
   npx wrangler d1 migrations apply LEADERBOARD_DB --local
   ```

3. Start the Worker locally:

   ```bash
   npx wrangler dev
   ```

See [ARCHITECTURE.md](ARCHITECTURE.md) for system internals and [DEPLOY.md](DEPLOY.md) for deployment notes.

## Testing

From the repository root, you can run the full CI check for this project:

```bash
scripts/ci/test.sh blt-pool
```

Or run each check directly inside `blt-pool/`:

1. Install Python test dependencies:

   ```bash
   pip install -r requirements-dev.txt
   ```

2. Verify Python syntax for the Worker and services:

   ```bash
   python -m compileall -q src/worker.py src/services
   ```

3. Run the Python test suite:

   ```bash
   python -m pytest test_worker.py test_forge_leaderboard.py -q
   ```

4. Run the forge `/mentor` tests:

   ```bash
   node --test 'forge/*.test.mjs'
   ```

## Opening a Pull Request on git.owaspblt.org

1. Fork [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT) and create a focused branch off `main`.
2. Make your changes and run the relevant checks above.
3. Commit your changes, and include AI attribution if applicable per [AI_POLICY.md](../AI_POLICY.md).
4. Push your branch to your fork and open a pull request on [git.owaspblt.org/BLT/pulls](https://git.owaspblt.org/BLT/pulls), referencing the related issue (e.g., `Fixes #<number>`) and listing the tests you ran.
