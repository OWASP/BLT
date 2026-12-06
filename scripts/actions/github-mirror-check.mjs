// Checks that the read-only GitHub mirror (github.com/OWASP/BLT) keeps up with main on
// git.owaspblt.org. Run hourly by .forkmesh/github-mirror-check.yml.
//
//   node scripts/actions/github-mirror-check.mjs              open or close the alert issue through the job API
//   node scripts/actions/github-mirror-check.mjs --dry-run    print the verdict; change nothing
//
// The forge pushes main to GitHub itself (repository Settings, Mirror; it tries about every 11 minutes).
// When that push keeps failing, usually because the GitHub token in the mirror settings expired, nothing
// else shows it: on 2026-11-18 the token expired and GitHub fell 309 commits behind before anyone noticed.
// So this script compares GitHub's main with the checkout's main. When a commit GitHub lacks is older
// than LAG_MINUTES, or GitHub's main is not in the forge's history at all, it opens one issue (titled
// ISSUE_TITLE) saying so. When GitHub has caught up, it comments on that issue and closes it.
// If GitHub can't be reached, the run says so and changes nothing.
import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import * as forge from "./forge.mjs";

export const GITHUB_URL = "https://github.com/OWASP/BLT";
export const LAG_MINUTES = 60;
export const ISSUE_TITLE = "GitHub mirror is behind git.owaspblt.org";

function git(root, ...args) {
  const result = spawnSync("git", args, { cwd: root, encoding: "utf8" });
  return { ok: result.status === 0, out: (result.stdout || "").trim(), err: (result.stderr || "").trim() };
}

export function githubMain(root = forge.ROOT) {
  const result = git(root, "ls-remote", `${GITHUB_URL}.git`, "refs/heads/main");
  const sha = result.ok ? result.out.split(/\s+/)[0] : "";
  return /^[0-9a-f]{40}$/.test(sha) ? sha : null;
}

/** {inSync, behind, lagMinutes, diverged} for GitHub's main `remote` against the checkout's HEAD. */
export function compare(remote, { root = forge.ROOT, now = Date.now() } = {}) {
  const head = git(root, "rev-parse", "HEAD").out;
  if (remote === head) return { inSync: true, behind: 0, lagMinutes: 0, diverged: false };
  const known = git(root, "cat-file", "-e", `${remote}^{commit}`).ok;
  if (!known || !git(root, "merge-base", "--is-ancestor", remote, head).ok) {
    return { inSync: false, behind: 0, lagMinutes: Infinity, diverged: true };
  }
  const missing = git(root, "rev-list", "--reverse", "--format=%ct", "--no-commit-header", `${remote}..${head}`)
    .out.split("\n").filter(Boolean);
  const oldest = Number(missing[0]) * 1000;
  const lagMinutes = Math.floor((now - oldest) / 60000);
  return { inSync: lagMinutes < LAG_MINUTES, behind: missing.length, lagMinutes, diverged: false };
}

/** The open alert issue's number, or null. */
export function openAlert(root = forge.ROOT) {
  const dir = join(root, ".forkmesh", "issues", "open");
  if (!existsSync(dir)) return null;
  for (const number of readdirSync(dir)) {
    const file = join(dir, number, `issue-${number}.json`);
    if (!existsSync(file)) continue;
    const record = JSON.parse(readFileSync(file, "utf8"));
    if (record.title === ISSUE_TITLE && String(record.status || "open") === "open") return Number(number);
  }
  return null;
}

export function alertBody(remote, verdict) {
  const state = verdict.diverged
    ? `GitHub's main (\`${remote.slice(0, 10)}\`) is not in the forge's history, so the mirror can't fast-forward it.`
    : `GitHub's main (\`${remote.slice(0, 10)}\`) is ${verdict.behind} commit(s) behind; the oldest one it lacks is ` +
      `${Math.round(verdict.lagMinutes / 60)} hour(s) old.`;
  return [
    `The read-only mirror at ${GITHUB_URL} is not keeping up with main here. ${state}`,
    "",
    "The forge pushes main to GitHub itself. To fix it:",
    "",
    "1. Open this repository's Settings, Mirror, and read the last push error.",
    "2. `could not read Username` or a refused token means the GitHub token expired or was revoked. " +
      "Make a new one (a fine-grained token for OWASP/BLT with Contents, Issues and Pull requests read " +
      "and write, or a classic token with `repo`) and save it there.",
    "3. The next push (within about 11 minutes) catches GitHub up.",
    "",
    "This issue closes itself once GitHub's main matches. Checked hourly by " +
      "`.forkmesh/github-mirror-check.yml`.",
  ].join("\n");
}

async function main() {
  const dryRun = process.argv.includes("--dry-run");
  const remote = githubMain();
  if (!remote) {
    console.log(`Could not read main from ${GITHUB_URL}; nothing changed.`);
    return;
  }
  const verdict = compare(remote);
  const alert = openAlert();
  console.log(`GitHub main ${remote.slice(0, 10)}: ${verdict.inSync ? "in sync" : "behind"}` +
    (verdict.diverged ? " (not in forge history)" : verdict.behind ? ` (${verdict.behind} commit(s), ${verdict.lagMinutes} min)` : "") +
    (alert ? `; alert issue #${alert} is open` : ""));
  if (dryRun) return;
  if (verdict.inSync && alert) {
    await forge.comment(alert, `GitHub's main matches again (\`${remote.slice(0, 10)}\`). Closing.`);
    await forge.closeIssue(alert);
    console.log(`Closed #${alert}.`);
  } else if (!verdict.inSync && !alert) {
    const issue = await forge.createIssue({ title: ISSUE_TITLE, body: alertBody(remote, verdict) });
    console.log(`Opened ${issue?.number ? `#${issue.number}` : "the alert issue"}.`);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) forge.run(main);
