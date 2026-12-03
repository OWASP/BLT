# Dependency updates (Renovate)

Every Monday at 03:41 UTC, `.forkmesh/renovate.yml` looks for dependency updates across the
monorepo and proposes them as pull requests. This follows the plan agreed in
[discussion #1](https://git.owaspblt.org/BLT/discussions/1).

## What it covers

| Manager | Files | Applied? |
| --- | --- | --- |
| `npm` | every `package.json`, with `package-lock.json` regenerated | yes |
| `pep621` | `pyproject.toml`, with `uv.lock` regenerated | yes |
| `pip_requirements` | `requirements*.txt` | yes |
| `pub` | `pubspec.yaml` (Flutter) | listed on the dashboard only |
| `cargo` | `blt-cli/Cargo.toml` | listed on the dashboard only |
| `custom.regex` | the wrangler pin in `scripts/*.sh` (`npx --yes wrangler@x.y.z`) | yes, with the wrangler group |

Not covered:

- **GitHub Actions.** The forge runs `.forkmesh/*.yml`, whose steps are all `run:` (the runner drops
  `uses:` steps), so there are no action versions to pin. No folder ships `.github/workflows` any more.
- **Bundled output.** `**/dist/**` is ignored. blt-action's runtime `dependencies` (`@actions/core`,
  `@actions/github`) are compiled into `blt-action/dist/index.js` by ncc, so bumping them alone ships
  nothing. They are listed on the dashboard; update them by hand together with `npm run build`.
  Its devDependencies (mocha, nock, ncc, axios) are updated like any other.

The runner has no Flutter or Rust toolchain, so Flutter and Rust updates can't be applied or tested
there. Update them by hand from the dashboard list. CDN pins in HTML (`cdnjs`, `jsdelivr`,
`unpkg`) are out of scope for now: bumping one needs its SRI hash updated too.

Configuration is in [`renovate.json`](../renovate.json):

- `minimumReleaseAge: 3 days`: a version has to be at least three days old before it is proposed.
- Groups are **per project folder**: each folder's non-major npm and Python updates go in one pull
  request, `renovate/<folder>-non-major`, titled `deps(<folder>): update non-major dependencies`.
  CI then tests only that folder, and the folder's maintainers can review it alone. Each major
  update gets its own pull request per folder (`renovate/<folder>-<package>-<major>.x`).
  `renovate.json` names the groups (`non-major`, `pytest`, ...); `apply.mjs` puts the folder in front.
- **wrangler** is the one group across the whole monorepo (`renovate/wrangler`, majors in
  `renovate/major-wrangler`): every Worker's devDependency and the exact version `scripts/deploy.sh`
  and `scripts/worker-data/create-kv.sh` run (`npx --yes wrangler@4.165.0`). The deploy used to run
  `wrangler@4`, so any new 4.x release deployed every Worker unreviewed; now a new wrangler deploys
  only after its pull request is merged.
- `prConcurrentLimit: 5`: at most five of the bot's pull requests are open at once. `apply.mjs`
  reads it (and `labels`) from `renovate.json`, since Renovate itself opens nothing here. Groups get
  free slots in this order: wrangler, then each folder's non-major group (by folder name), then the rest.
- `labels: ["dependencies"]` goes on the Dependency Dashboard issue. The forge can't label a pull
  request from a job yet (the job API labels issues only), so the pull requests carry `deps(<folder>)`
  in their title instead; search the pull list for `deps(` to find them.
- Weekly: the workflow's cron (Mondays 03:41 UTC, off-peak) is the schedule; `renovate.json` sets
  none, so a manual run always sees every update.
- No automerge. Every pull request waits for a maintainer, as agreed in the discussion. CI does not
  yet tell "tested" apart from "skipped" (missing toolchain, low memory, or no row in
  `scripts/ci/tests.tsv`), so a green check alone is not enough to merge.

## How it runs

ForkMesh has no Gitea- or GitHub-style API, so Renovate can't open pull requests on the forge by
itself. The job therefore runs in two stages ([`scripts/renovate/run.sh`](../scripts/renovate/run.sh)):

1. **Lookup.** Renovate (pinned, on a pinned and checksum-verified Node 24; the runner has Node 22)
   runs with `platform=local` and `reportType=file`. It only reads the checkout and the package
   registries. It runs once per project folder, because one run over the whole repository held
   every npm document it fetched and peaked near 1 GB, and Actions jobs are capped at 700 MB with
   no swap. Per folder the peak is about 550 MB. The on-disk cache is shared, so each registry
   document is downloaded once.
2. **Apply** ([`scripts/renovate/apply.mjs`](../scripts/renovate/apply.mjs)). For each group, in
   slot order (wrangler, each folder's non-major group, then majors):
   - the edits are made in a scratch worktree: manifest values (and the wrangler pin) are changed in place, and
     `npm install --package-lock-only --ignore-scripts` or `uv lock --upgrade-package
     name==version` regenerates the lockfile with the exact versions Renovate chose. A folder whose
     lockfile can't be regenerated is left out of the group and named on the dashboard;
   - the change is committed as `blt-renovate` and sent to the forge's pull inbox as a signed
     patch (the same `forkmesh-pull-event-v2` signature the web client makes;
     [`forge-pulls.mjs`](../scripts/renovate/forge-pulls.mjs)). The head is the group's name,
     such as `renovate/npm-minor`; nothing is pushed to the repository;
   - at most **5** of the bot's pull requests are open at once. Groups beyond that wait for a slot;
   - when a group's open pull request lists a different set of updates (newer versions, or more
     packages), the next run sends a revision of the same pull request. Each description ends with
     `<!-- blt-renovate:<head>:<fingerprint> -->`, so an unchanged group is left alone;
   - a pull request **closed** without merging is not proposed again until the group's update set
     changes (newer versions appear).
3. **Dashboard.** An open issue titled "Dependency Dashboard" (opened by the workflow through the
   job API, label `dependencies`) gets a comment listing the open pull requests, the groups
   waiting for a slot, closed groups, open pull requests no group proposes any more, the listed-only
   updates (Flutter, Rust, blt-action's bundled dependencies) and any problems. A comment is only
   posted when this list changed since the last one.

## Moving from the old grouping (December 2026)

Until December 2026 the groups spanned the monorepo: `renovate/npm-minor` (pull #82),
`renovate/python-minor` (#83), plus `renovate/actions-core-3.x` (#86, an `@actions/core` major
that ships nothing without a `dist` rebuild). After the change those heads match no group: the
dashboard lists them under "No longer proposed", and each still holds one of the five slots until
it is merged or closed. Merging #82 and #83 first means their updates are not proposed again as
per-folder pull requests; closing them instead has the next run propose them per folder. Close #86
either way. `renovate/wrangler` (#84) and `renovate/major-wrangler` (#85) keep their heads; #84 gets
a revision that adds the `scripts/deploy.sh` pin.

## Setup

- **`BLT_RENOVATE_SEED`** (Settings → Actions secrets): 32 random bytes, base64url or 64 hex
  characters, for example `openssl rand -hex 32`. Its Ed25519 public key is the pull requests'
  author. Without it the job only refreshes the dashboard.
- Pull requests from a key that no forge account owns are shown with the claimed name
  `blt-renovate`, and their CI runs wait for a maintainer's approval (Approve on the pull
  request's checks). To have CI start by itself, register the key's public key to a bot account
  and mark that account as a trusted author. The live key is
  `-OClLpjVyQ_-ypEAL4fDmaqyvhc6mdeyUg-Y6uR2gsc` (the author of pull #82); from a seed, print it with
  `BLT_RENOVATE_SEED=... node -e 'import("./scripts/renovate/forge-pulls.mjs").then((m) => console.log(m.makePullSigner(process.env.BLT_RENOVATE_SEED).author))'`.
- No bot token: the dashboard issue goes through the job API with the run's own `FORKMESH_TOKEN`,
  and pull requests are signed with the seed. Nothing needs write access to the repository.
- **`GH_API_TOKEN`** (optional, already used by other workflows) lifts the anonymous GitHub rate
  limit for lookups that go through GitHub.

## Running it by hand

- Actions → "Renovate: dependency updates" → Run workflow, with `mode` `pulls` (default), `report`
  (dashboard only) or `dry-run` (build the patches and print the dashboard; changes nothing).
- Locally: `scripts/renovate/run.sh --dry-run`. Downloads go to `RENOVATE_WORK_DIR` (default
  `$TMPDIR/blt-renovate`).

## Reviewing a Renovate pull request

1. Read the table in the description and each package's changelog, majors especially.
2. Check which projects CI tested. A project shown as `SKIPPED`, or one with no tests, needs a
   local run (`scripts/ci/test.sh <project>`).
3. Lockfile-only rows (marked "(lockfile)") change only what is installed, not the declared range.
4. Packages that touch auth, crypto or the Worker runtime (`cryptography`, `pyjwt`, `wrangler`,
   `@cloudflare/workers-types`, ...) deserve a deploy to a test Worker first.
