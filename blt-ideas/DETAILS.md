# BLT Ideas — Brief Overview

A short reference of BLT brainstorming ideas for potential future development.

---

## Purpose

Synthesizes community direction (Discussion #5495). Each standalone idea fits one 350-hour development slot. These are currently brainstorming ideas and not official project commitments yet.

---

## 2027 ideas

Ideas for 2027 use IDs ending in `-27` (`A-27`, `B-27`, ...) and go in this section. None have been added yet. See [Adding an idea](README.md#adding-an-idea).

---

## 2026 ideas

Everything from here down is about the 2026 ideas. Where the text uses a letter on its own ("A", "E.1"), it means the 2026 idea, `A-26` or `E.1-26`.

---

### Idea A-26 — CVE Detection & Validation Pipeline

[View full details →](Idea-A-26.md)

**One line:** Opt-in pipeline from scanner/GitHub → NVD validation → GHSC model and verification UI/API.

---

### Idea B-26 — Security Contribution Gamification & Recognition

[View full details →](Idea-B-26.md)

**One line:** Consume verified security contributions to award BACON/badges, reputation tiers, leaderboards, and challenges.

**Description:** Listens for verified GHSC (or equivalent) events and awards rewards idempotently: BACON, badges, reputation tiers (Beginner → Trusted), severity-weighted leaderboards, and security challenges. Includes admin audit and basic fraud controls. Does not do detection or NVD; assumes a feed of verified contributions (real or mocked).

**Add-on (optional): light C (education bridge)**  
Idea B-26 can be extended with a **light C** add-on in the same 350-hour slot. Light C is _not_ a separate idea: it adds read-only APIs and an optional webhook that expose badge/reputation and leaderboard data (no raw CVE or vulnerability details). Future education platforms can use these to unlock courses or show contributor standing. No labs, no curriculum — just the APIs so B's outputs can drive education tooling. The **recommended** approach is **B + light C** as one idea.

---

### Idea C-26 — blt-education Platform (standalone)

[View full details →](Idea-C-26.md)

**One line:** Tiered learning tracks, hands-on labs, auto-quizzes, and instructor review workflows.

---

### Idea D-26 — Knowledge Sharing & Community Impact (standalone)

[View full details →](Idea-D-26.md)

**One line:** Anonymized aggregation, public dashboards, reports, and remediation playbooks.

---

### Idea E.2-26 — PR Readiness Tracker & Contributor Dashboard

[View full details →](Idea-E.2-26.md)

**One line:** Web-based PR readiness checker with CI aggregation, discussion analysis, reviewer intent detection, and a contributor-facing dashboard.

**Description:** A single 350-hour effort that answers "when is this PR actually ready?" in one place. **CI aggregation** combines all GitHub check runs and commit statuses into one pass/fail/pending state. **Discussion analysis** classifies review comments (e.g. actionable vs non-actionable vs resolved) and tracks thread resolution so contributors know what still needs a response. **Reviewer intent detection** distinguishes blocking feedback from suggestions and nitpicks (with support for common bots like CodeRabbit, Cursor, etc.). Contributors drop PRs into a **web dashboard** to track readiness across multiple PRs, re-check after addressing feedback, and get a clear status (e.g. READY, ACTION_REQUIRED, CI_FAILING). Can integrate with BLT's GitHub workflows and optionally feed into verification pipelines (e.g. Idea A-26) later. Inspired by the [Good To Go](https://dsifry.github.io/goodtogo/) approach (deterministic PR readiness) but adds a BLT-hosted web UI and deeper discussion/reviewer-intent analysis.

---

### Idea E.1-26 — AI-Assisted Security Remediation Triage Platform

[View full details →](Idea-E.1-26.md)

**One line:** Advisory security triage for PRs with explainable insights on security-relevant changes and remediation guidance.

**Description:** Extends Idea E.2-26 with a security-focused triage layer that analyzes PR diffs, CI results, and review context to identify potential security hardening issues (e.g., unsafe TLS configuration, token handling, CI/CD injection risks). Findings are _advisory only_ and exposed as GitHub check annotations/comments and a BLT-hosted web view. No exploit storage, no automated blocking, and no CVE detection.

**Scope-notes:**

- Deterministic rules first; optional ML assistance for prioritization
- Human-in-the-loop review to reduce false positives
- Builds directly on Idea E.2-26's CI aggregation and discussion analysis
- Optional future integration with Idea A-26 is out of scope

---

### Idea F-26 — Contributor Security Reputation Graph (Quality-First Leaderboards)

[View full details →](Idea-F-26.md)

**One line:** Quality-driven contributor reputation and leaderboard system that ranks trust and impact instead of raw activity.

**Description:** Implements a security-first reputation graph that aggregates verified security contributions across BLT (PR fixes, reviews, remediation outcomes) and computes contributor trust scores. The system emphasizes signal quality over volume, weighting factors like fix correctness, severity impact, review usefulness, and false-positive rates. Provides maintainers with confidence signals for triage and delegation, and exposes read-only APIs for downstream systems (rewards, dashboards, education). Designed with opt-in visibility, auditability, and strong anti-gaming controls.

---

### Idea G-26 — NetGuardian: Distributed Autonomous Security Scanning & Validation Platform

[View full details →](Idea-G-26.md)

**One line:** Community-powered security scanning platform with distributed scanning, real vulnerability detection, and responsible disclosure workflows.

**Description:** Replaces stubbed scanners with real vulnerability detection, introduces distributed scanning via secure volunteer clients, adds result validation and false-positive filtering, enables autonomous discovery (CT logs, GitHub, blockchain), and improves disclosure workflows. Focuses on accuracy, validation, and responsible disclosure to help identify real-world vulnerabilities.

---

### Idea H-26 — BLT Growth: Sizzle-First Contributor Progress & AI-Guided Issue Recommendation

[View full details →](Idea-H-26.md)

**One line:** Time-aware contributor growth system that uses Sizzle (time tracking) to drive personal progress, AI-guided "what to work on next," and proactive mentoring on PR merge.

**Description:** A single 350-hour effort that answers "where am I in my journey?" and "what should I work on next, and why?" for each contributor. Two delivery modes: (1) **Dashboard-based recommendations** where contributors pull AI-guided suggestions, and (2) **PR merged guidance** where the AI proactively reaches out when a PR is merged with "here's what you learned" + "here's your next challenge." **Progress tracker** shows where contributors actually spent time (Sizzle), skill focus inferred from Sizzle `focus_tag` (when set) and Issue labels (fallback) — e.g., XSS → SQLi → auth progression — and a **meaningful contribution** signal (alignment with BLT core vs slop). **AI-guided issue recommendation** suggests concrete next issues with **why this issue**, **what you'll learn**, and **estimated time** (~8h from Sizzle patterns). Gives **maintainers** capacity visibility and smart issue–contributor matching. Includes **Celery async infrastructure** for reliable LLM calls and **webhook extension** for PR merged events. AI uses Gemini free tier (or local model). Distinct from Idea B-26 (rewards) and Idea F-26 (leaderboards); H = personal growth + direction.

**Scope notes:**
- Sizzle alignment: Add optional `focus_tag` and `github_pr_url` to TimeLog
- Async infrastructure: Celery + Redis for background LLM calls
- Progress tracker: Journey view, skill focus, meaningful vs slop signal
- AI recommendations: Gemini free tier; "why this issue" + "what you'll learn"
- PR merged guidance: Webhook extension + Celery task + AI guidance + notification delivery
- Dashboard & APIs: Web UI, REST endpoints, testing, docs

---

### Idea I-26 — First-Time Contributor Experience & AI-Assisted Security Guide

[View full details →](Idea-I-26.md)

**One line:** Security-first onboarding, documentation clarity, and an AI-assisted guide to help contributors understand BLT and OWASP expectations before contributing.

**Description:** Improves BLT's first-time contributor experience by addressing onboarding, navigation, and documentation gaps that lead to insecure or low-quality contributions. The effort introduces a clear "start here" walkthrough for new users, security-focused information architecture, and contribution clarity pages that explain what qualifies as a security contribution and why PRs may be rejected. Includes a constrained, explain-only AI Security Guide embedded into the website that answers contributor questions in beginner-friendly language using BLT documentation, GitHub Discussions, and OWASP public resources (e.g. OWASP Top 10, Cheat Sheet Series). The AI does not review code, analyze diffs, approve PRs, or generate exploit guidance; it is strictly scoped to explanation, clarification, and linking to authoritative sources.

---

### Idea J-26 — BLT Cybersecurity News API with Vulnerability Intelligence Dashboard

[View full details →](Idea-J-26.md)

**One line:** Cybersecurity intelligence platform that transforms public CVEs, advisories, and security news into a personalized vulnerability intelligence dashboard, API, and newsletter.

**Description:** Builds a BLT cybersecurity intelligence platform that transforms public CVEs, advisories, and security news into a personalized vulnerability intelligence dashboard, API, and newsletter for OWASP BLT users. Each vulnerability is presented as part of a broader security intelligence view—linking CVEs, advisories, and reported incidents to affected technology stacks, risk categories, and observed attack patterns. The platform helps users quickly understand what happened, who was impacted, and why it matters, without performing vulnerability detection, validation, or disclosure workflows.

---
### Idea N-26 — RAG AI Bot for Intelligent Onboarding & Security Learning

[View full details →](Idea-N-26.md)

**One line:** Replace the inoperative chatbot with a RAG-powered AI assistant for user/contributor onboarding, CVE result clarification, security education without disclosing vulnerabilities and other features.

---

### Idea L-26 — Automated Bounty & Reward Pipeline System

[View full details →](Idea-L-26.md)

**One line:** Complete automated pipeline for bug bounties and rewards with GitHub integration, social media automation, and native payment processing.

**Description:** Comprehensive dual-system approach combining automated vulnerability reporting with bacon rewards and a native bounty management system. Features GitHub integration via `/bounty - $X` commands, automated issue listing on website, contributor registration system, maintainer verification workflows, and `/reward` command for automated payouts. Includes bacon reward distribution for verified organizations, automated X (Twitter) posting for community presence, and native payment gateway integration. Creates two complementary systems: vulnerability reporting with bacon incentivization, and bounty management kinda like an open source Opire/Algora for faster adoption and community growth.

---

### Idea M-26 — CVE Remediation Pipeline (sits on top of discovery from Idea A-26 and/or Idea G-26 (NetGuardian))

[View full details →](Idea-M-26.md)

**One line:** Full remediation lifecycle from discovery to AI-verified fix: consumes findings from discovery (performed by Idea A-26 and/or Idea G-26 (NetGuardian), or both) via webhooks, tracks merged fixes, verifies root cause is addressed and identifies related patterns, and emits verified remediation events to B.

**Description:** A 350-hour effort with a **different purpose** from Idea A-26. Discovery in the ideas list can be performed by **either Idea A-26 or Idea G-26 (NetGuardian), or both** — A and G overlap on discovery. Idea M-26 does **remediation** only: it consumes findings from whichever discovery source(s) exist (A and/or G) via webhooks and manages the full lifecycle from discovered → merged → AI verified. Core value: fix quality (AI verification that root cause is addressed, similar patterns elsewhere), remediation dashboard, and verified events to Idea B-26. Does not conflict with Idea E.2-26 (E = pre-merge readiness: CI, discussion, reviewer intent; M = post-merge: did the fix truly resolve the CVE, related patterns, ready to count for B).

---

### Idea K-26 — Core BLT Frontend Migration to Next.js/TypeScript

[View full details →](Idea-K-26.md)

**One line:** Migrate BLT frontend from Django templates to Next.js/TypeScript on Cloudflare Pages for edge-optimized, zero-latency global access.

---

### Idea O-26 — BLT-Smart-Reporter AI Explainer

[View full details →](Idea-O-26.md)

**One line:** Modernize the OWASP BLT browser extension with restored functionality and AI-assisted vulnerability reporting.

---

### Idea P-26 — Secure API Development & Migration to Django Ninja

[View full details →](Idea-P-26.md)

**One line:** Deliver a secure, fast v2 API on Django Ninja alongside existing DRF v1, then deprecate v1 with OpenAPI-first SDKs.

---

### Idea Q-26 — Toasty: AI Triage & Responsible Disclosure Assistant

[View full details →](Idea-Q-26.md)

**One line:** AI-powered triage and responsible disclosure assistant for vulnerability management.

---

### Idea R-26 — BLT Flutter App Modernization & Mobile Contributor Companion

[View full details →](Idea-R-26.md)

**One line:** Modernize the BLT Flutter mobile app as a contributor companion tool.

---

### Idea S-26 — BLT-CVE Explorer & Resilient Multi-Source CVE Mirror

[View full details →](Idea-S-26.md)

**One line:** Build a resilient CVE data explorer with multi-source mirroring capabilities.

---

### Idea T-26 — BLT Target Registry

[View full details →](Idea-T-26.md)

**One line:** Passive directory of security-friendly projects for vulnerability research.

---

### Idea U-26 — Pre-Contribution Security Intent & Risk Guidance

[View full details →](Idea-U-26.md)

**One line:** Provide security intent and risk guidance before contributors submit code.

---

### Idea V-26 — Unified Event-Driven Gamification Engine

[View full details →](Idea-V-26.md)

**One line:** Event-driven gamification engine for unified rewards and recognition across BLT.

---

### Idea W-26 — BLT Security Campaigns

[View full details →](Idea-W-26.md)

**One line:** Time-bound, maintainer-friendly security campaigns with curated issues and progress tracking.

---

### Idea X-26 — RepoTrust Score

[View full details →](Idea-X-26.md)

**One line:** A single, explainable 0-100 security-health score for OSS repos.

---

### Idea Y-26 — SecureCall: Privacy-First Video Call Note Taker for Bug Disclosure Discussions

[View full details →](Idea-Y-26.md)

**One line:** A secure video call note taker that doesn't save transcriptions and can be useful when talking securely about bug disclosures.

---

### Idea Z-26 — BLT-MCP: Model Context Protocol Server for Complete BLT Interface

[View full details →](Idea-Z-26.md)

**One line:** A Model Context Protocol (MCP) server that provides comprehensive, AI-agent-friendly access to all aspects of BLT including issues, repos, contributions, rewards, and workflows.

---

## Differentiation (standalone options)

| Idea | Focus | Beneficiaries | Dependencies | Risk level |
|------|-------|---------------|--------------|------------|
| A-26 | Detection + validation | Maintainers, contributors | NVD, scanning | High (false positives) |
| B-26 | Rewards + recognition | Active contributors | Verified signals (or mocks) | Medium (gaming, economics) |
| C-26 | Education platform | New contributors | Content, mentoring | Medium (content burden) |
| D-26 | Knowledge sharing | OSS ecosystem | Aggregated data, governance | Medium (privacy) |
| E.2-26 | PR readiness & workflow | Contributors, maintainers | GitHub API, (optional) BLT auth | Medium (API limits, parsers) |
| E.1-26 | Security triage for PRs | Contributors, maintainers | Idea E.2-26, CI signals | Medium (false positives) |
| F-26 | Trust & reputation scoring | Maintainers, reviewers | Verified contributions, BLT data | Medium (gaming, privacy) |
| G-26 | Security scanning platform | Security researchers, maintainers | Scanning tools, volunteer clients | Medium (accuracy, disclosure) |
| H-26 | Contributor growth + time-aware recommendations | Individual contributors, maintainers | Sizzle (time tracking), Gemini free tier (or local LLM), GitHub API | Medium (Sizzle adoption, LLM quality) |
| I-26 | First-time contributor onboarding | New contributors | BLT documentation, OWASP resources | Low (content organization) |
| J-26 | Vulnerability intelligence | BLT users, security teams | Public CVE feeds, security advisories | Medium (data quality, aggregation) |
| N-26 | AI-assisted onboarding & security learning (RAG) | New users, contributors, maintainers | OWASP public resources, GitHub Discussions (read-only), Public CVE feeds | Low–Medium (hallucinations) |
| L-26 | Automated bounty & reward pipeline | Contributors, maintainers, organizations | GitHub API, payment gateway, social media APIs | Medium (payment processing, automation complexity) |
| M-26 | CVE remediation lifecycle | Maintainers, contributors | Idea A-26 and/or G (discovery), AI verification | Medium (AI accuracy, pattern detection) |
| K-26 | Frontend migration to Next.js | All users, developers | Django API backend, Cloudflare Pages | Medium (migration complexity, feature parity) |
| O-26 | Browser extension modernization | Bug reporters, contributors | Browser APIs, BLT API | Low–Medium (cross-browser compatibility) |
| P-26 | API v2 migration to Django Ninja | API consumers, developers | Existing DRF v1 API | Medium (migration path, SDK generation) |
| Q-26 | AI triage & disclosure assistant | Maintainers, security researchers | BLT/GitHub events, vector store | Medium (PII detection, false positives) |
| R-26 | Flutter mobile app | Mobile contributors | BLT API, Firebase/push notifications | Medium (offline mode, platform consistency) |
| S-26 | CVE explorer & mirror | BLT users, security teams | NVD, GitHub Advisory feeds | Medium (sync reliability, API rate limits) |
| T-26 | Target registry | Security researchers, maintainers | Public disclosure policies, security.txt | Low (moderation overhead) |
| U-26 | Pre-contribution security guidance | New contributors | GitHub API, AI models | Low–Medium (guidance quality, adoption) |
| V-26 | Event-driven gamification engine | All contributors, maintainers | BLT events, Celery/Redis | Medium (ledger consistency, event replay) |
| W-26 | Security campaigns | Maintainers, contributors | Issue tracking, campaign templates | Low (scope definition, engagement) |
| X-26 | RepoTrust security score | Founders, maintainers | BLT data, dependency health APIs | Medium (scoring fairness, signal quality) |
| Y-26 | Privacy-first video call note taker | Security researchers, maintainers | WebRTC, speech-to-text API, LLM | Medium (privacy trust, external APIs) |
| Z-26 | MCP server for BLT | AI agents, developers, automation tools | BLT backend, OAuth 2.0 | Medium (protocol maturity, abuse prevention) |

---

## Decision guide

Choose by primary goal (one idea per slot):

- **Rewards & recognition for verified security work** (BACON, badges, leaderboards, education bridge) → **Idea B-26 + light C**
- **CVE detection & verification pipeline** (GHSC, NVD, maintainer verification UI/API) → **Idea A-26**
- **PR readiness & merge workflow** (CI aggregation, discussion analysis, reviewer intent, web dashboard) → **Idea E.2-26**
- **PR security triage** (advisory security insights, remediation guidance, GitHub annotations) → **Idea E.1-26**
- **Structured education & knowledge sharing** (labs, playbooks, dashboards, approval workflow) → **Idea C-26 + D-26** (combined into one 350h effort)
- **Contributor growth, time-aware progress, and AI-guided "what to work on next"** (Sizzle-first, personal dashboard, maintainer capacity) → **Idea H-26 (BLT Growth)**
- **Trust & reputation scoring for contributors** (verified contribution tracking, explainable trust scores, anti-gaming controls) → **Idea F-26**
- **Distributed security scanning platform** (volunteer clients, real vulnerability detection, responsible disclosure) → **Idea G-26 (NetGuardian)**
- **First-time contributor experience** (onboarding, documentation clarity, AI-assisted security guide) → **Idea I-26**
- **Vulnerability intelligence & news** (CVE aggregation, dashboard, API, newsletter) → **Idea J-26**
- **Automated bounty & reward pipeline** (GitHub integration, social automation, native payment processing) → **Idea L-26**
- **CVE remediation lifecycle** (AI-verified fixes, pattern detection, verified events to Idea B-26) → **Idea M-26**
- **Frontend modernization** (Next.js/TypeScript, Cloudflare Pages, edge optimization) → **Idea K-26**
- **Browser extension for bug reporting** (modernized extension, AI-assisted reporting) → **Idea O-26**
- **API v2 development** (Django Ninja migration, OpenAPI-first SDKs, secure endpoints) → **Idea P-26**
- **AI triage assistant** (event ingestion, duplicate detection, responsible disclosure) → **Idea Q-26 (Toasty)**
- **Mobile contributor companion** (Flutter app, bug reporting, BACON tracking) → **Idea R-26**
- **CVE explorer & mirror** (multi-source aggregation, search, watchlists) → **Idea S-26**
- **Target registry** (passive directory, disclosure policies, security-friendly projects) → **Idea T-26**
- **Pre-contribution guidance** (security intent & risk awareness before coding) → **Idea U-26**
- **Event-driven gamification** (Pub/Sub architecture, rule engine, double-entry ledger) → **Idea V-26**
- **Security campaigns** (time-bound sprints, curated issues, progress tracking) → **Idea W-26**
- **RepoTrust score** (0-100 security health score, explainable signals, actionable guidance) → **Idea X-26**
- **Privacy-first secure video calls** (ephemeral note-taking for disclosure discussions, zero persistence) → **Idea Y-26**
- **AI-agent-friendly platform integration** (MCP server, resources/tools/prompts, Claude Desktop support) → **Idea Z-26**

---

## Cross-cutting notes

- **A and G overlap on discovery:** Idea A-26 (CVE Detection & Validation Pipeline) and Idea G-26 (NetGuardian) both perform discovery (A = scanner/GitHub → NVD → GHSC; G = distributed scanning). They can overlap; discovery in the ideas list can be performed by either A or G or both. Idea M-26 (CVE Remediation Pipeline) consumes findings from whichever discovery source(s) exist.
- **Decoupling B from A:** B is designed around a generic "verified security contribution" event; it does not require Idea A-26. Fixtures or a small admin UI can supply events during development; A→B integration is optional later.
- **A + B in one 350-hour slot:** Not recommended; both need focused scope, testing, and pilot time. Treat as two separate ideas.
- **C + D combined:** One 350-hour effort is possible: education platform (tracks, labs, quizzes, review) plus knowledge-sharing (anonymization, dashboards, playbooks, approval workflow). Shares data and governance concerns.
- **Idea E.2-26 and A:** E (PR readiness) is independent. Optionally, "PR ready" from E could later feed into A's pipeline (e.g. only consider PRs for GHSC once readiness is READY or after manual triage), but that integration is out of scope for a single 350h slot.
- **Idea E.1-26 and E:** E.1 builds directly on Idea E.2-26's CI aggregation and discussion analysis, adding security-focused triage. Can be done as a standalone idea or as an extension.
- **Idea H-26 and B:** H (BLT Growth) focuses on personal growth and AI-guided recommendations; B focuses on rewards and leaderboards. H can optionally feed a "meaningful contribution" or alignment score to B for reward weighting, but H does not implement BACON or leaderboards itself. They are complementary: B = "you earned X"; H = "here's your growth path and what to do next."
- **Idea F-26 as foundation for B:** F (trust & reputation) provides the scoring engine that B (rewards) can leverage. However, F is designed as a standalone system with read-only APIs. B can operate independently with simple contribution counts during development; F→B integration is a natural evolution but not required.
- **F and A synergy:** A (detection & validation) produces verified fix events that F uses to build reputation scores. F's trust scores can help A prioritize which contributors' submissions to fast-track. Both benefit from shared data but can run independently.
- **Standalone F scope:** Idea F-26 focuses on the scoring engine, data model, anti-gaming controls, and API layer. UI/dashboards for displaying scores are minimal (admin-only); consumer-facing displays would be built by Ideas B, C, or D as integrations.
- **Idea G-26 independence:** G (NetGuardian) is a standalone security scanning platform. It can optionally feed findings to Idea A-26 for validation, but operates independently with its own scanning infrastructure and volunteer network.
- **Idea I-26 impact:** I (first-time contributor experience) improves onboarding across all ideas by establishing clear documentation, navigation, and expectations. Benefits all other ideas by reducing low-quality or insecure contributions.
- **Idea J-26 as intelligence layer:** J (vulnerability intelligence) aggregates public security data for awareness and visibility. Does not perform detection or validation like Idea A-26, but can complement it by providing context on disclosed vulnerabilities.
- **Idea L-26 automation scope:** L (automated bounty & reward pipeline) focuses on workflow automation and payment processing. Integrates with existing BLT bot infrastructure and can complement Idea B-26's reward system by providing the bounty management layer. Social media automation increases community visibility across all ideas.
- **Idea Y-26 for disclosure security:** Y (SecureCall) provides privacy-first video call note-taking specifically for sensitive bug disclosure discussions. Natural fit for Idea A-26 (CVE Detection) workflows and Idea M-26 (Remediation Pipeline) where maintainers and researchers need to discuss vulnerabilities without retention risk. Ephemeral architecture ensures no long-term storage of exploit details.
- **Idea Z-26 as integration layer:** Z (BLT-MCP) provides standardized, AI-agent-friendly access to all BLT features. Complements multiple ideas by exposing their capabilities through MCP protocol: Idea B-26 (rewards/badges), Idea F-26 (reputation scores), Idea H-26 (AI recommendations), Idea N-26 (RAG bot). Positions BLT as MCP-native platform for AI agents like Claude Desktop.

---

## Hours Analysis

### 🎯 Ideas Well-Scoped to 350 Hours

| Idea | Hours | Status | Notes |
|------|-------|--------|-------|
| **C-26** - Education Platform | 320-330 | ✅ Well-scoped | Content creation is less AI-acceleratable |
| **E.2-26** - PR Readiness Dashboard | 350 | ✅ Well-scoped | Good timeline breakdown |
| **E.1-26** - Security Triage | 350 | ✅ Well-scoped | Builds on Idea E.2-26 |
| **G-26** - NetGuardian | 330 | ✅ Well-scoped | Security domain needs expertise |
| **H-26** - BLT Growth | 350 | ✅ Well-scoped | Sizzle-first approach is clear |
| **L-26** - Bounty Pipeline | 350 | ✅ Well-scoped | Payment systems need careful implementation |

### ⚡ May Be Faster with AI (250-320 hours)

| Idea | Estimated with AI | Status | Recommendation |
|------|------------------|--------|----------------|
| **K-26** - Frontend Migration | 250-280 | ⚠️ Fast with AI | Add stretch goals or deeper testing |
| **J-26** - News API | 280-320 | ⚠️ Fast with AI | Consider adding advanced features |

### ⚠️ Need Scope Clarification

| Idea | Issue | Recommendation |
|------|-------|----------------|
| **A-26** - CVE Pipeline | No timeline | Add detailed phase breakdown |
| **B-26** - Gamification | Unclear if includes "light C" | Clarify scope, may be 400+ hours with light C |
| **D-26** - Knowledge Sharing | Too short (200-250h) | Combine with Idea C-26 or expand scope |

### 🔴 May Need Scope Reduction

| Idea | Estimated Hours | Status | Recommendation |
|------|----------------|--------|----------------|
| **F-26** - Reputation Graph | 400-500 | ⚠️ Too ambitious | Focus on core engine, defer standalone app |
| **I-26** - Onboarding | 400-450 | ⚠️ Too ambitious | Simplify AI guide, focus on key pages |

### AI Acceleration Impact

**🚀 High Impact (50-70% faster)**
- UI/Dashboard development
- API endpoint creation
- TypeScript/component migration
- Data pipeline setup

**Ideas:** K, J, E, H, L

**⚙️ Medium Impact (30-50% faster)**
- Infrastructure code
- Integration logic
- Basic CRUD operations

**Ideas:** C, E.1, I

**🎓 Low Impact (10-30% faster)**
- Security algorithm design
- Educational content creation
- Anti-gaming logic
- Domain-specific validation

**Ideas:** A, B, F, G

### Key Takeaway

> While AI coding significantly accelerates UI/API-heavy ideas (K, J, E, H, L), it has limited impact on those requiring **security expertise and domain knowledge** (A, F, G). Ideas C, E, G, H, and L are **best calibrated** for 350 hours considering AI assistance.

---

## Interested Contributors

We would like to acknowledge the following interested contributors who have expressed interest in contributing to BLT:

- **DonnieBLT** - Maintainer and mentor

_This section will be updated as contributors express interest in these ideas._

---

_Last Updated: January 2027_
