# Contributing to OWASP BLT

Thanks for helping. All BLT work happens on our own forge, **[git.owaspblt.org/BLT](https://git.owaspblt.org/BLT)**:
issues, pull requests, discussions and reviews. [github.com/OWASP/BLT](https://github.com/OWASP/BLT) is a read-only
mirror and the old gitlab.com/owasp-blt projects are retired; don't open issues or pull requests there.

Before you start, read the [AI Policy](https://git.owaspblt.org/BLT/blob/AI_POLICY.md) and the
[Code of Conduct](https://git.owaspblt.org/BLT/blob/CODE_OF_CONDUCT.md). Security problems go through
[SECURITY.md](https://git.owaspblt.org/BLT/blob/SECURITY.md), never a public issue.

## New here? Your first pull request on the forge

The short version; the sections below have the details.

1. **Make an account.** Sign up at [git.owaspblt.org](https://git.owaspblt.org) and verify your email. Your GitHub
   account doesn't carry over; the forge is its own site.
2. **Pick an issue.** Start with [good first issues](https://git.owaspblt.org/BLT/issues?label=good%20first%20issue).
   Read the issue and its comments; if someone is already assigned, pick another one.
3. **Check for existing work.** Before starting implementation, check the issue's linked pull requests
   and comments for ongoing work. Then search open pull requests using the issue number and relevant
   keywords from the issue title and description, as a related pull request may not be linked to the issue.
   If an existing pull request addresses the same functionality, coordinate with its author or a maintainer
   before starting overlapping work.
4. **Claim it.** Comment `/assign` on the issue. The bot replies and assigns you. You can claim another issue once
   your pull request for this one says `Fixes #N`. Open it within 24 hours or post an update on the issue, or the
   claim is released after a warning; comment `/unassign` if you change your mind. Want help? Comment `/mentor` to
   ask for a mentor; if none has room the bot says so, and you can ask in `#project-blt` instead.
5. **Fork and branch.** Press **Fork** on [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT), clone your fork, and
   create a branch named after the project folder: `git switch -c blt-leaf/fix-login-redirect`.
6. **Change one folder, then test it.** Stay inside the project folder the issue is about and run
   `scripts/ci/test.sh <folder>`.
7. **Push and open the pull request.** Push the branch to your fork, then choose **Contribute: Open pull request**
   on your fork's page. Target `BLT` `main`, fill in the **AI model** field (`None` if you used no AI), and write
   `Fixes #123` in the description so the pull request is linked to its issue (the issue closes after the merge).
8. **Wait for CI.** On your first pull requests a maintainer has to approve the CI run before it starts. That can
   take a while; you don't need to ask.
9. **Get one approval.** A pull request needs passing CI and at least one approval from someone other than you; then
   a maintainer decides and merges (see [Reviews and approval](#reviews-and-approval)). If nobody has reviewed after a
   few days, comment on the pull request mentioning a reviewer (`@name`), or post the link once in `#project-blt` on
   the [OWASP Slack](https://owasp.org/slack/invite). Answer every review comment. Push fixes to the same branch on
   your fork, then open your pull request and press **Update pull request**. No force push is needed; comments and
   reviews stay.

Stuck? Ask on the issue, in [Discussions](https://git.owaspblt.org/BLT/discussions), or in `#project-blt`.
[SUPPORT.md](https://git.owaspblt.org/BLT/blob/SUPPORT.md) lists where each kind of question goes.

## How the repository is laid out

BLT is one monorepo. Each project is a top-level folder with its own README, tests, licence and deploy config:

| Path | What it is |
|---|---|
| `blt-*/` | One folder per project (`blt-api`, `blt-next`, `blt-leaf`, ...), mostly Cloudflare Workers |
| `scripts/` | Shared tooling: `ci/test.sh` (tests), `deploy.sh` (deploys), `readme/` (README generator), `routing/projects.tsv` |
| `.forkmesh/` | Forge workflows (CI, deploys, scheduled jobs), the issue ledger and repository settings |
| `docs/` | Repository-wide docs, for example [workflows.md](https://git.owaspblt.org/BLT/blob/docs/workflows.md) |

### Finding the right folder

- The Projects table in the [README](https://git.owaspblt.org/BLT) lists every project with a one-line description and its live site.
- [`scripts/routing/projects.tsv`](https://git.owaspblt.org/BLT/blob/scripts/routing/projects.tsv) maps each folder to its display name and old repository names. For example, `blt-api/` is BLT-API, and <https://git.owaspblt.org/BLT/BLT-API> opens that folder.
- Issues carry a project label named after the folder, for example `blt-leaf`.

## Find something to work on

- [Good first issues](https://git.owaspblt.org/BLT/issues?label=good%20first%20issue): small, well-scoped tasks for newcomers.
- One project's issues: `https://git.owaspblt.org/BLT/issues?label=<folder>`, for example [`?label=blt-leaf`](https://git.owaspblt.org/BLT/issues?label=blt-leaf). The issue list filters on one label at a time.

To claim an issue, comment `/assign` on it (you need to be signed in). You can hold one open assignment at a time;
open a pull request within 24 hours or comment `/unassign` to release it. The issue shows a small bar with the time
left; after 18 quiet hours you get a reminder, and at 24 hours the issue is released for someone else. Every issue also has a **copy AI prompt**
you can paste into a coding agent to start.

## Workflow: fork, branch, pull request

1. Sign in to [git.owaspblt.org](https://git.owaspblt.org) and **fork** the BLT repository.
2. Clone your fork (copy the clone URL from your fork's page) and create a branch:

   ```bash
   git clone <your-fork-clone-url> BLT
   cd BLT
   git switch -c blt-leaf/fix-login-redirect
   ```

3. Make your change inside the project folder. Keep it to one issue and one concern; don't touch unrelated projects,
   and don't let an agent reformat or rewrite code the issue didn't ask about
   (see [Keep pull requests scoped](https://git.owaspblt.org/BLT/blob/AI_POLICY.md#keep-pull-requests-scoped)).
4. Run that project's tests (see below).
5. Push to your fork and choose **Contribute: Open pull request** on the forge to open a pull request into `BLT` `main`.
6. Fill in the pull request form, including the required **AI model** field, and link the issue it addresses (for example `#123`).

On your first pull requests a maintainer approves the CI run before it starts
(regular contributors are trusted and run straight away). CI runs the tests of every folder your push touches, and a merge to `main` deploys
the changed projects automatically.

## Reviews and approval

- **Approvals help a maintainer decide; they don't merge on their own.** A pull request needs at least one approval
  from someone other than its author, and passing CI. It doesn't need every listed reviewer to approve. More
  approvals and careful reviews make it easier to judge that a change is ready, and a maintainer makes that call
  and merges. There is no fixed review time: maintainers are volunteers and merge when they can.
- **Anyone can review.** You don't need to be a maintainer or be asked. Read the diff, run the tests if you can, and
  approve, comment or request changes. You can't review your own pull request. Reviews earn points on the
  leaderboard, so a careful review is worth your time; see the [AI Policy](https://git.owaspblt.org/BLT/blob/AI_POLICY.md)
  for reviews drafted with AI.
- **Change requests are for real problems.** Say what has to change and why. When the author pushes a fix, come back
  and approve or say what is still missing.
- **An addressed change request doesn't hold a pull request forever.** If the author has fixed what a reviewer asked
  for and the reviewer hasn't come back, the maintainer can weigh the fix themselves and dismiss that review.
- **Asking for a re-review.** After you push the fix, reply on each review thread you addressed, then leave a comment
  that mentions the reviewers (for example `@reviewer ready for another look`). Please be patient; don't repost
  the request or ping maintainers directly to hurry a merge.

## Tests

```bash
scripts/ci/test.sh blt-leaf              # one project
scripts/ci/test.sh blt-leaf blt-api      # several
scripts/ci/test.sh --changed main        # the folders your branch changed
```

The commands per project live in [`scripts/ci/tests.tsv`](https://git.owaspblt.org/BLT/blob/scripts/ci/tests.tsv).
Python projects get a fresh virtualenv; Node, Rust and Flutter projects need those toolchains installed. Behaviour
changes need a test. Each project's README has its own setup and local-run instructions.

## Commit and pull request conventions

- **Commit subject:** start with the project folder, then a short summary in the imperative or as a plain statement:
  `blt-next: save bug reports through blt-api`. For changes to several projects, list them
  (`blt-flutter, blt-extension: ...`); for repository-wide changes use the area (`README: ...`, `docs: ...`).
- **Body:** say why, not only what. Wrap at about 72 characters.
- **AI disclosure (required):** every pull request fills in the **AI model** field with the model(s) and tool you
  used, for example `Claude Opus 5.5 via Claude Code`, or `None`. The forge enforces this
  (`.forkmesh/pulls.json` sets `requireAiDisclosure`). Commits written or substantially edited by an agent end with
  a trailer naming the model (details in the [AI Policy](https://git.owaspblt.org/BLT/blob/AI_POLICY.md#disclose-the-tool-and-model)):

  ```
  Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
  ```

- **Pull request description:** what changed, why, and how you tested it. Small, focused pull requests get reviewed faster.
- Never commit secrets, tokens or `.env` files.
- Don't edit the generated README sections (between `<!-- ...-START -->` and `<!-- ...-END -->`); they are rebuilt by
  `scripts/readme/update_readme.py`.

## Licensing

Each project has its own `LICENSE` file; most are AGPL-3.0. Your contribution is licensed under the licence of the
folder you change. See [LICENSE](https://git.owaspblt.org/BLT/blob/LICENSE).

## Getting help

See [SUPPORT.md](https://git.owaspblt.org/BLT/blob/SUPPORT.md): ask on the issue, in a forge discussion, or in
`#project-blt` on the OWASP Slack.
