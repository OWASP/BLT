---
schema: forkmesh-discussion-v1
number: 2
title: GSoC 2027: Monorepo Footprint Audit & Consolidation Idea Draft
category: Ideas
status: open
createdAt: 1797786013996
author: xP8W3X91Iym28V8rRGc5g9kJmYCRBUiCSI1sKA7ZQvM
authorName: ojaswa
type: open
id: open-web-1797786013996-v5ydz1
ts: 1797786013996
sig: ljXubiEdTawQzSDX4Ybg_o3Nx33dTFb3T4g0Rel5ID6tZdKKlvG_aKpGWezHA1p1BXvc6gh2l3KFhVNsw5PjAA
---

Following Donnie's note about revisiting our subprojects to reduce BLT's footprint for GSoC 2027, I ran an inventory across the monorepo (`scripts/deploy/projects.tsv`, `scripts/ci/tests.tsv`, `blt-home/public/_shared/blt-nav.js`, `blt-waypoint/public/forge_data.json`, `.forkmesh/*.yml`, and per-folder `wrangler.toml` / READMEs).

Since `BLT#347` sets up the `blt-ideas/2027/` cycle structure and `OWASP/www-community#1399` adds the BLT placeholder on `gsoc2027ideas.md`, here is the current footprint breakdown plus a draft 2027 idea for maintainer review before anything goes into `blt-ideas/2027/`.

---

## 1. Current Monorepo Footprint

- **Project directories:** 58 (`57` `blt-*` folders + `my-gsoc-tool`)
- **Deployed targets (`scripts/deploy/projects.tsv`):** 55 (`51` JS/Python Workers, `2` `pywrangler` Workers, `2` deploy scripts: `blt-sizzle`, `blt-timer`)
- **Not deployed:** 3 (`blt-core`, `blt-legacy`, `blt-netguardian-client`)
- **Missing from CI (`scripts/ci/tests.tsv`):** 10 (`blt-autopatch`, `blt-core`, `blt-dash`, `blt-design`, `blt-docs`, `blt-gitcaster`, `blt-ideas`, `blt-ketchup`, `blt-owasp-wich`, `blt-start`)
- **Cloudflare bindings:** 10 D1 databases, 14 KV namespaces, 9 Workers with cron config (scheduled via `blt-cron`)
- **Waypoint snapshot (`blt-waypoint/public/forge_data.json`):** 28 Gold, 6 Silver, 22 Bronze (plus `coderabbit` unrated; `blt-blog` and `blt-core` are not in the snapshot)

---

## 2. Candidate Groups for Review (Keep / Merge / Archive)

*(Nothing here assumes unilateral removal — any retired subdomain would keep HTTP redirects so old links don't 404.)*

### A. Empty Stubs, Landing-Only Pages, and Standalone Demos
| Folder | Files | Deployed | CI | Waypoint | Notes | Question for Maintainers |
|---|---|---|---|---|---|---|
| `blt-core` | 1 | No | No | — | Only holds `.forkmesh/info.json`; actual monolith code is in `blt-legacy` | Remove placeholder folder and keep alias in `scripts/routing/projects.tsv`? |
| `blt-autopatch` | 9 | Worker | No | Bronze (57%) | README notes it is landing-page only with no patching implemented yet | Archive until active work starts, or fold into `blt-toasty` / `blt-action`? |
| `blt-dash` | 11 | Worker | No | Bronze (86%) | Static single-page cybersecurity dashboard | Keep standalone, or fold/archive if demo-only? |
| `blt-gitcaster` | 12 | Worker | No | Bronze (86%) | Client-side GitHub activity sportscaster | Keep or fold under community/showcase pages? |
| `blt-enforcement` | 11 | Worker | No | Bronze (79%) | Static trademark/repo-comparison UI (trademark check is demo) | Keep, fold into `blt-owasp-wich`, or archive? |

### B. Small Onboarding, Docs, and Directory Micro-Sites
| Folder | Files | Deployed | CI | Waypoint | Notes | Question for Maintainers |
|---|---|---|---|---|---|---|
| `blt-start` | 9 | Worker | No | Bronze (93%) | Static contributor start page (`start.owaspblt.org`) | Merge content into `blt-docs` (`docs.owaspblt.org`) and redirect? |
| `blt-nexus` | 14 | Worker | No | Bronze (79%) | Directory of BLT projects and ambassadors | Fold into `blt-home` + `blt-profiles`? |
| `blt-design` | 122 | Worker | No | Bronze (79%) | Static BLT design system (`design.owaspblt.org`) | Keep (add CI check) or move into `blt-docs`? |

### C. Overlapping OWASP GitHub Trackers (5 Separate Workers, 4 Separate KV Namespaces)
All 5 inspect OWASP repositories and run separate scrapers/schedules:

| Folder | Bindings | CI | Waypoint | Purpose |
|---|---|---|---|---|
| `blt-owasp-projects` | KV, Assets | Python | Silver (93%) | OWASP project repo status, cards, and open issues |
| `blt-owasp-metadata` | KV, Assets | Node | Gold (100%) | Aggregates `index.md` metadata for OWASP projects/chapters |
| `blt-owasp-bumper` | KV, Assets | Node | Gold (100%) | Finds idle OWASP repos and sends reminder issues |
| `blt-owasp-wich` | Assets | No | Bronze (93%) | Scores GitHub repos against 100 OWASP compliance points |
| `blt-tomato` | KV, Assets | Node | Bronze (86%) | Scrapes `FUNDING.yml` across OWASP projects |

**Question:** Can these share one backend data-collection pipeline / Worker (e.g., under `blt-owasp-projects`) with separate views, instead of 5 independent Workers and 4 KV stores?

### D. Overlapping GSoC, Slack, Work-Tracking, and PR Tools
- **GSoC Dashboards:** `blt-gsoc` (KV, Node) and `my-gsoc-tool` (KV, Node) both track GSoC student activity and milestones. Could `my-gsoc-tool` live as a route inside `blt-gsoc`?
- **Slack Bots:** `blt-lettuce` (D1, Cron, Python) and `blt-sammich` (D1, Python) are both OWASP BLT community Slack Workers. Worth merging into one Slack Worker?
- **Work / Check-in Apps:** `blt-timer` (D1, Python + Flutter desktop) and `blt-sizzle` (D1, Cron, Python) both track BLT work/progress.
- **PR / Triage Automation:** `blt-toasty` (issue triage + proposed Quality Gate in README), `blt-preflight` (pre-PR security guidance), `blt-leaf` (PR readiness), `blt-action` (`/assign`), and `blt-pool` (`/mentor`, leaderboard). Can `blt-preflight` / `blt-leaf` signals feed directly into `blt-toasty` / `blt-waypoint` to cut duplicated webhooks and D1 tables?
- **Legacy Monolith:** `blt-legacy` (1,802 files, not deployed) — track remaining blockers for full cutover to `blt-next` + `blt-api` before archiving.

---

## 3. Draft GSoC 2027 Idea (for `blt-ideas/2027/` Once Scope Is Agreed)

> **BLT Footprint Reduction & Platform Consolidation (350h — Large)**
> **Repository:** `https://git.owaspblt.org/BLT`
>
> **Summary:** Consolidate overlapping Workers, retire unused stubs, unify shared data pipelines, and get every remaining deployed project passing CI cleanly without breaking live URLs.
>
> **Key Work Areas:**
> 1. **Final Audit & Route Map:** Lock down the Keep / Merge / Archive list with maintainers; inventory all Cloudflare Workers, D1/KV bindings, cron jobs, and `<blt-nav>` routes.
> 2. **Consolidation:** Merge overlapping micro-sites and trackers (such as the OWASP repo trackers, duplicate GSoC/Slack Workers, and static onboarding pages) into shared Workers/hubs.
> 3. **Safe Retirement & Redirects:** Archive retired folders cleanly, decommission unused Cloudflare bindings, and add redirects so existing `*.owaspblt.org` links keep working.
> 4. **CI & Waypoint Guardrails:** Bring 100% of remaining deployed projects under `scripts/ci/tests.tsv` and verify `scripts/ci/test.sh --all` passes cleanly.
>
> **LLM Usage Considerations:** Any AI-assisted refactoring or test migration will follow `AI_POLICY.md` and OWASP GSoC AI guidelines, with all diffs manually reviewed, disclosed per commit, and verified by CI.

---

Which of the projects in Sections A–D should stay standalone vs. be marked for merge/archive? Once we narrow that down, I can help update the 2027 idea doc (`blt-ideas/2027/`) and `gsoc2027ideas.md`.
