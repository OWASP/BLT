// node --test scripts/actions/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { ISSUE_TITLE, LAG_MINUTES, alertBody, compare, openAlert } from "./github-mirror-check.mjs";

function repo() {
  const root = mkdtempSync(join(tmpdir(), "mirror-check-"));
  const git = (args, env = {}) => execFileSync("git", args, { cwd: root, encoding: "utf8", env: { ...process.env, ...env } }).trim();
  git(["init", "-q"]);
  // The check reads committer dates.
  const commit = (seconds) => {
    git(["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", `at ${seconds}`],
      { GIT_COMMITTER_DATE: `@${seconds}` });
    return git(["rev-parse", "HEAD"]);
  };
  return { root, commit };
}

test("compare: same tip, recent commits and old missing commits", () => {
  const { root, commit } = repo();
  const now = 1_800_000_000_000;
  const old = commit(now / 1000 - 3 * 3600);
  const middle = commit(now / 1000 - 2 * 3600);
  const head = commit(now / 1000 - 5 * 60);
  assert.deepEqual(compare(head, { root, now }), { inSync: true, behind: 0, lagMinutes: 0, diverged: false });
  // GitHub has `middle`; the one commit it lacks is 5 minutes old, so the mirror still has time.
  assert.equal(compare(middle, { root, now }).inSync, true);
  // GitHub has only `old`; `middle` has been missing for longer than LAG_MINUTES.
  const behind = compare(old, { root, now });
  assert.equal(behind.inSync, false);
  assert.equal(behind.behind, 2);
  assert.ok(behind.lagMinutes >= LAG_MINUTES);
  assert.match(alertBody(old, behind), /2 commit\(s\) behind/);
});

test("compare: GitHub's main unknown to the forge counts as diverged", () => {
  const { root, commit } = repo();
  commit(1_700_000_000);
  const verdict = compare("0".repeat(40), { root });
  assert.equal(verdict.inSync, false);
  assert.equal(verdict.diverged, true);
  assert.match(alertBody("0".repeat(40), verdict), /not in the forge's history/);
});

test("openAlert finds the open alert issue by title", () => {
  const { root } = repo();
  const write = (side, number, record) => {
    const dir = join(root, ".forkmesh", "issues", side, String(number));
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, `issue-${number}.json`), JSON.stringify(record));
  };
  assert.equal(openAlert(root), null);
  write("open", 3, { title: "something else", status: "open" });
  write("closed", 4, { title: ISSUE_TITLE, status: "closed" });
  assert.equal(openAlert(root), null);
  write("open", 5, { title: ISSUE_TITLE, status: "open" });
  assert.equal(openAlert(root), 5);
});
