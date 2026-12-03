# Contributing to OWASP BLT docs

## Start from the right repository

OWASP BLT is documented across several repositories. Start in the repository that owns the change:

| Repository | Current status | Use it for |
| ---------- | -------------- | ---------- |
| [BLT-docs](https://git.owaspblt.org/BLT/BLT-Docs) | Current documentation repository | MkDocs pages, documentation navigation, writing standards, and contributor guidance. |
| [BLT-Next](https://git.owaspblt.org/BLT/BLT-Next) | Current frontend repository | User-facing product workflows, frontend layout, and Worker routes serving the BLT-Next application. |
| [BLT-API](https://git.owaspblt.org/BLT/BLT-API) | Current API repository | API service work, platform integration code, API tests, and API-owned operational notes. |
| [BLT-Jobs](https://git.owaspblt.org/BLT/BLT-Jobs) | Current jobs/community repository | Jobs portal work, community portal content, and related automation workflows. |
| [BLT-Sizzle](https://git.owaspblt.org/BLT/BLT-Sizzle) | Current check-in repository | Organization check-in workflows, contributor activity tracking, and scheduled reminders. |
| Other BLT support repositories | Migration status should be confirmed | Metadata, project catalog, discovery, and automation modules that may still have historical GitHub locations. |

If a repository is migration-pending or unclear, confirm the current location with maintainers before opening new work.

## Work from an issue or work item

Track work as issues on [git.owaspblt.org/BLT](https://git.owaspblt.org/BLT/issues). Link the issue in the pull request so reviewers can understand the reason for the change.

Older GitHub and GitLab repositories are read-only history or mirrors; don't open issues there.

## Keep changes reviewable

Prefer small, focused pull requests. A documentation change should usually cover one topic, one workflow, or one repository page.

Avoid large rewrites unless maintainers have agreed on the scope first. If a larger cleanup is needed, split it into reviewable parts such as navigation changes, content rewrites, link updates, and follow-up corrections.

## Documentation contribution workflow

1. Create a branch with a short, descriptive name.
2. Edit Markdown under `docs/`.
3. Update `mkdocs.yml` navigation when adding, moving, or renaming pages.
4. Run the strict documentation build:

   ```bash
   uvx --with-requirements requirements.txt mkdocs build --strict
   ```

5. Open a pull request with a summary of the change and the verification command you ran.

## Code contribution workflow

Use the setup, test, and deployment instructions from the repository that owns the code. Do not copy setup commands from another BLT repository unless that repository explicitly shares the same tooling.

For code changes:

- Follow the repository-specific development setup.
- Run the relevant tests before opening a pull request.
- Do not commit secrets, API keys, tokens, generated credentials, or local `.env` files.
- Avoid changing unrelated files.
- Keep generated output out of the commit unless the repository explicitly requires it.

## Reviews and approval

The full rules are in [CONTRIBUTING.md](https://git.owaspblt.org/BLT/blob/main/CONTRIBUTING.md#reviews-and-approval). In short:

- A pull request needs at least one approval from someone other than its author, and passing CI. Every listed reviewer does not need to approve. More approvals and careful reviews help a maintainer judge that a change is ready; the maintainer makes that call and merges. There is no fixed review time: maintainers are volunteers and merge when they can.
- Anyone can review except the author of the pull request. Reviews earn points on the leaderboard.
- Request changes only for real problems, and say what has to change. When the author pushes a fix, come back and approve or say what is still missing.
- If the author has fixed what a reviewer asked for and the reviewer has not come back, the maintainer can weigh the fix and dismiss that review.
- To ask for a re-review, reply on each review thread you addressed, then comment on the pull request mentioning the reviewers. Please be patient; do not repost the request or ping maintainers directly to hurry a merge.

## Review checklist

- [ ] The change uses a professional, direct tone.
- [ ] The change contains no emojis.
- [ ] Internal links are relative and resolve in MkDocs.
- [ ] BLT project links use `https://git.owaspblt.org/BLT/<Project>`.
- [ ] Migration-pending repositories are labeled as such.
- [ ] Product and architecture claims are supported by current repository context.
- [ ] `uvx --with-requirements requirements.txt mkdocs build --strict` passes.
- [ ] Screenshots, diagrams, or assets are included only when they are needed and reviewed.

## Using AI

AI tools are welcome. Follow the [BLT AI Policy](https://git.owaspblt.org/BLT/blob/main/AI_POLICY.md): you own and must understand and test every line you submit, keep the pull request to the changes the issue needs (no drive-by rewrites or reformatting), disclose the model you used in the pull request's AI model field, check any AI-assisted review before you post it, and keep secrets out of AI services. See also [Agentic development guidance](agentic-development.md).

## Communication

Use project maintainers, discussions and issues on git.owaspblt.org to clarify scope before making broad changes. OWASP community channels, including OWASP Slack, can help contributors find the right maintainer or project area, but implementation decisions should be recorded in the repository that owns the work.
