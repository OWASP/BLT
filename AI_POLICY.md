# AI Policy for Contributors

OWASP BLT is a pro-AI project. Coding agents, chat assistants, review bots and local models all help good work reach
the project faster, and we want you to use them. We also value human input immensely, even when the human is using
AI. This policy says how to do both.

## The short version

- **Use AI.** Claude Code, Codex, Copilot, Cursor, a local model: all welcome, for code, tests, docs, issues and reviews.
- **You own it.** You understand every line, you have run it, and you can explain it in review. "The AI did it" is
  never an answer.
- **Stay in scope.** One issue, one concern. No drive-by rewrites, reformatting or renames the issue didn't ask for.
- **Say which tool.** Fill in the pull request's **AI model** field (or `None`), and add a `Co-Authored-By:` trailer
  to agent-written commits.
- **Reviews are real reviews.** AI can help you review; you still own what you post.
- **Keep secrets and vulnerabilities out of AI services and public places.** Report security issues privately.

## You own your pull request

Every issue has a **copy AI prompt** you can paste into your agent to start. It gets you started; it doesn't finish
the job. The person who opens a pull request is responsible for all of it, whatever tools produced it. Before you
submit:

1. **Read the whole diff** and be able to explain every change. If you can't explain a line, remove it or find out
   what it does.
2. **Run the tests locally:** `scripts/ci/test.sh <project>`. Don't rely on CI to tell you whether it works, and test
   behaviour changes by hand too.
3. **Check what the AI invented.** Agents make up functions, config keys, flags, packages, links, issue numbers and
   CVEs. Check each one against the real code or docs.
4. **Write the description yourself:** what changed, why, and how you tested it. Not a generic AI summary.

If you are new to programming or to BLT, use AI to learn rather than to skip the learning. Mentors and reviewers will
ask about your changes.

## Keep pull requests scoped

Agents make big diffs easy to produce and hard to review. "Too many unrelated changes" is the most common review
comment on AI-assisted pull requests here, so:

- **Change only what the issue needs.** No reformatting, reordering imports, renaming, rewording docs or "tidying"
  code you didn't otherwise have to touch, and no changes to other projects' folders.
- **Tell your agent the scope** ("only change files in `blt-leaf/`, don't reformat"), then check `git diff --stat`
  before you push and revert anything that doesn't belong.
- **Spotted something else worth fixing?** Open an issue or a separate pull request for it.
- **No contribution farming:** many trivial pull requests (typo sweeps, rewording) opened to collect points.

## Disclose the tool and model

**Pull requests.** The forge requires the **AI model** field. Name the model and the tool that ran it, for example
`Claude Opus 5.5 via Claude Code`, `GPT-5 via Codex`, `Copilot (VS Code)` or `Qwen2.5-Coder 32B via Ollama`, or
write `None`. If AI did a large part of the work, add a sentence saying which part ("the agent wrote the tests; I
wrote the migration"). That tells reviewers where to look harder; it doesn't count against you.

**Commits.** When an agent writes or substantially edits a commit, end it with a trailer naming the model, using
whatever name and address your tool emits:

```
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

**Issues and comments.** AI-drafted is fine. Say so briefly ("drafted with Claude, checked by me") and check every
fact, path and link first.

Hiding AI use, or writing `None` when it isn't true, is a conduct issue, not a formatting mistake.

## Reviews

Anyone can review a pull request, and AI-assisted reviews are welcome. The reviewer owns the review:

- **Read the diff yourself** and check what the AI tells you before you post it. Drop findings you can't confirm.
- **Add your own judgement.** A pasted AI summary that restates the diff adds nothing. Say what you checked, what you
  ran, and what is wrong or right about the change.
- **Approve only what you have actually checked.** An approval tells the maintainer you looked; don't approve on an
  AI's say-so.
- **Say if AI helped** ("reviewed with Claude"), as for comments.

Maintainers may dismiss reviews that are unchecked AI output.

## Low-effort AI contributions

Maintainers' and reviewers' time is the project's scarcest resource. When a pull request or issue looks like
unreviewed AI output (unrelated changes, invented APIs or links, a description that doesn't match the diff, an author
who can't answer questions about it):

- **Any reviewer** may request changes and point the author to this policy, for example "please cut this to the
  changes the issue needs (see AI_POLICY.md, Keep pull requests scoped)". You don't owe it a line-by-line review.
- **Maintainers** may ask the author to split or rescope it, or close it without a detailed review. The author is
  welcome to open a focused version.
- **Repeated** low-effort or undisclosed AI submissions can lead to a block.

## Security

- **Never paste secrets into third-party AI services:** API keys, tokens, passwords, `.env` files, production data,
  private vulnerability details or unpublished advisories. Agents read files too, so keep secrets out of their reach.
  Use a local model for anything sensitive.
- **Report vulnerabilities privately** through the **Security** tab of the repository on git.owaspblt.org (see
  [SECURITY.md](https://git.owaspblt.org/BLT/blob/SECURITY.md)). Never in a public issue, pull request, chat or AI conversation.
- **AI-found vulnerabilities are welcome**, reported privately as above. Confirm the finding first: include a
  reproducer, state the severity honestly, and remove anything the tool made up (endpoints, versions, stack traces).
  Reports we can't reproduce will be closed.
- **Check AI-suggested dependencies.** Models suggest packages that don't exist or are typosquats. Confirm it's the
  real, maintained package with a compatible licence, and prefer no new dependency.
- **Review generated code for security bugs** (injection, missing authorization, XSS, unsafe deserialization, secrets
  in code or logs) as you would anyone's code.

## Licensing

Each project has its own `LICENSE` in its folder, mostly AGPL-3.0. Everything you submit must be compatible with it,
AI-generated code included. If AI output looks like a copy of existing code, find the original and check its licence
and attribution, or write it yourself. Don't put copyrighted, confidential or proprietary material into prompts.

## Google Summer of Code

GSoC applicants and contributors also follow the
[OWASP GSoC AI and LLM Usage Guidelines](https://community.owasp.org/initiatives/gsoc/gsoc_ai_usage_guidelines),
including the **"LLM Usage Considerations"** section in proposals and reports. Where the two differ, follow the
stricter rule, and talk to your mentor early about how you plan to use AI.

## Questions

Unsure whether something is OK? Ask on the issue, in a discussion on git.owaspblt.org, or in `#project-blt` on the
OWASP Slack before you submit. This policy will change as the tools do.

This policy draws on the [OWASP GSoC guidelines](https://community.owasp.org/initiatives/gsoc/gsoc_ai_usage_guidelines),
the [OWASP Cheat Sheet Series](https://github.com/OWASP/CheatSheetSeries/blob/master/CONTRIBUTING.md#use-of-ai) and
[OWASP AISVS](https://github.com/OWASP/AISVS/blob/main/CONTRIBUTING.md#ai-assisted-contributions) contributing
guides, and Michael Catanzaro's
[The Era of Software Quality, or the Era of Ostriches?](https://blogs.gnome.org/mcatanzaro/2026/10/02/the-era-of-software-quality-or-the-era-of-ostriches/)
on AI-found vulnerability reports.
