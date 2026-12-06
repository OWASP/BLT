# Your first contribution

All BLT work happens on the BLT forge, [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT): issues, pull requests, reviews and discussions. The [GitHub mirror](https://github.com/OWASP/BLT) is read-only, so don't open issues or pull requests there.

This page is the short path to a first pull request. The full rules are in [CONTRIBUTING.md](https://git.owaspblt.org/BLT/blob/CONTRIBUTING.md); read the [AI Policy](https://git.owaspblt.org/BLT/blob/AI_POLICY.md) and the [Code of Conduct](https://git.owaspblt.org/BLT/blob/CODE_OF_CONDUCT.md) before you start.

## 1. Make an account

Sign up at [git.owaspblt.org](https://git.owaspblt.org) and verify your email. Your GitHub account doesn't carry over; the forge is its own site.

## 2. Pick an issue and claim it

- Start with [good first issues](https://git.owaspblt.org/BLT/issues?label=good%20first%20issue), or filter by project folder, for example [`?label=blt-leaf`](https://git.owaspblt.org/BLT/issues?label=blt-leaf).
- Read the issue and its comments. If someone is already assigned, pick another one.
- Comment `/assign` on the issue. The bot assigns you. You can claim another issue once your pull request for this one says `Fixes #N`.
- Open the pull request within 24 hours or post an update on the issue; otherwise the claim is released after a warning. Comment `/unassign` to let it go.
- Comment `/mentor` if you would like a mentor for the issue. If none has room the bot says so; ask in `#project-blt` instead.

## 3. Fork, branch and change one folder

Press **Fork** on [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT), then clone your fork (copy the clone URL from your fork's page) and make a branch named after the project folder:

```bash
git clone <your-fork-clone-url> BLT
cd BLT
git switch -c blt-leaf/fix-login-redirect
```

BLT is one repository with a folder per project (see the [Project Map](projects.md)). Keep your change inside the folder the issue is about, and run that folder's tests:

```bash
scripts/ci/test.sh blt-leaf
```

## 4. Open the pull request

Push the branch to your fork, then choose **Contribute: Open pull request** on your fork's page.

- Target `BLT` `main`.
- Fill in the **AI model** field with the model and tool you used, or `None`. The forge won't accept the pull request without it.
- Write `Fixes #123` (your issue's number) in the description so the pull request is linked to the issue. The issue closes after the merge.
- Say what changed, why, and how you tested it.

On your first pull requests a maintainer approves the CI run before it starts. That can take a while; you don't need to ask.

## 5. Get it reviewed

A pull request needs passing CI and at least one approval from someone other than its author. Approvals help a maintainer decide; the maintainer judges when it's ready and merges (see [Reviews and approval](../developer-guide/contributing.md#reviews-and-approval)). Anyone can review, so reviewing other people's pull requests is a good way to learn the codebase too.

- If nobody has reviewed after a few days, comment on the pull request mentioning a reviewer (`@name`), or post the link once in `#project-blt` on the [OWASP Slack](https://owasp.org/slack/invite).
- Answer every review comment. Push fixes to the same branch on your fork, then open your pull request and press **Update pull request**. No force push is needed; comments and reviews stay.
- Maintainers are volunteers and merge when they can. Please don't repost the request.

## Where to ask questions

| Question | Where |
| -------- | ----- |
| About an issue you're working on | A comment on that issue |
| An idea or a general question | [Discussions](https://git.owaspblt.org/BLT/discussions) or `#project-blt` on the OWASP Slack |
| A security problem | [SECURITY.md](https://git.owaspblt.org/BLT/blob/SECURITY.md), never a public issue |

[SUPPORT.md](https://git.owaspblt.org/BLT/blob/SUPPORT.md) has the full list.
