// Releases stale `/assign` claims on BLT forge issues (git.owaspblt.org/BLT). Run hourly by
// .forkmesh/blt-action--unassign-stale.yml. This is the forge port of the stale-assignment
// unassign that BLT-Action (blt-action/src/index.js) and BLT-Pool's 2-hourly GitHub sweep did; BLT-Pool
// no longer handles /assign at all (issue #38).
//
//   node blt-action/forge/stale.mjs              close fixed issues; warn, then unassign, through the job API
//   node blt-action/forge/stale.mjs --dry-run    print what would happen; change nothing
//
// A claim is stale when the assignee has been quiet on the issue for STALE_HOURS (the clock starts at
// the claim and restarts with each verified comment the assignee posts there, and with each pull request
// of theirs that may be for it) and has no open pull request (a pull request that says which issues it
// fixes counts for those only). A closed or merged pull request only restarts the clock: it no longer
// keeps the claim forever. After WARN_HOURS, the assignee gets one warning comment;
// the claim is released only once that warning is WARN_GRACE_MS old. Only self-claims are released:
// `/assign` (claims recorded by the -actions bot or blt-tasks[bot]) and the web "claim" button. An
// assignment a maintainer made for someone else is left alone. An open pull request that says it
// fixes the issue ("Fixes #N", by anyone) also keeps the claim.
//
// A pull request into main that says it fixes the issue and has been merged closes the issue, as
// "Fixes #N" does on GitHub; closing it releases the claim (assign.mjs counts open issues only). An
// issue reopened after that merge, or already closed once for that pull request, is left alone.
//
// Pull requests are read anonymously from the forge's `forkmesh/pulls` ledger branch (no ledger yet
// means no pull requests). If the ledger can't be read, the run stops without changing anything.
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import * as forge from "../../scripts/actions/forge.mjs";
import { PR_HOURS, isBot, ledgerComments, loadIssue, isOpen, accountName, mention } from "./assign.mjs";
import { FORGE_URL, fetchJson, linkedPulls, mergedFix, readPulls } from "./pulls.mjs";

export { FORGE_URL, FORGE_REPO, PULL_LEDGER, parseFrontMatter, readPulls } from "./pulls.mjs";

export const HOUR_MS = 60 * 60 * 1000;
export const STALE_HOURS = PR_HOURS;
export const WARN_HOURS = 18;
// The run is hourly; a released claim's warning is at least WARN_GRACE_MS old, which allows for a late runner.
export const WARN_GRACE_MS = 5 * HOUR_MS;
export const MAX_ACTIONS_PER_RUN = 10;

const sameName = (a, b) => String(a ?? "").trim().toLowerCase() === String(b ?? "").trim().toLowerCase();
const toMs = (ts) => {
  const n = Number(ts || 0);
  return n > 1e12 ? n : n * 1000;
};

export const warningMarker = (name, since) => `<!-- blt-assign-stale-warning:${String(name).toLowerCase()}:${since} -->`;
export const releaseMarker = (name, since) => `<!-- blt-assign-stale:${String(name).toLowerCase()}:${since} -->`;
export const fixedMarker = (pull) => `<!-- blt-assign-fixed:${Number(pull)} -->`;

// ---- ledger -------------------------------------------------------------------------------------

/**
 * The event that gave `name` the issue, newest first: a `claim` (claimState "assigned") or a signed
 * `assignees` event listing them. Returns {ts, by, self} or null when the ledger doesn't say.
 */
export function assignment(record, name) {
  const events = (Array.isArray(record.events) ? record.events : []).slice().sort((a, b) => toMs(b?.ts) - toMs(a?.ts));
  for (const e of events) {
    if (e?.type === "claim" && sameName(e.assignee, name)) {
      if (String(e.claimState || "assigned") !== "assigned") return null; // released later, re-added another way
      const by = String(e.authorName || "");
      const self = (e.authorVerified === true && sameName(by, name)) || isBot(by);
      return { ts: toMs(e.ts), by, self };
    }
    if (e?.type === "assignees" && Array.isArray(e.assignees)) {
      if (!e.assignees.some((a) => sameName(a, name))) continue;
      const by = String(e.authorName || "");
      return { ts: toMs(e.ts), by, self: isBot(by) || String(e.id || "").startsWith("blt-assign-") };
    }
  }
  return null;
}

/** Newest verified comment `name` posted on the issue (ms), 0 if none. */
export function lastActivity(record, name) {
  let last = 0;
  for (const c of ledgerComments(record)) {
    if (c.authorVerified === true && sameName(c.authorName, name)) last = Math.max(last, toMs(c.ts));
  }
  return last;
}

/** When the stale warning for this claim period was posted by the -actions bot (ms), 0 if never. */
export function warnedAt(record, name, since) {
  const marker = warningMarker(name, since);
  let at = 0;
  for (const c of ledgerComments(record)) {
    if (c.authorVerified === true && isBot(c.authorName) && String(c.body || "").includes(marker)) at = Math.max(at, toMs(c.ts));
  }
  return at;
}

/** True when pull request `p` may be for issue `number`: one that says which issues it fixes counts for those only. */
const mayFix = (p, number) => !(number && p.issues?.length && !p.issues.includes(Number(number)));

/** True when `name` has an open pull request that may be for issue `number`. */
export function hasPull(pulls, name, number) {
  return pulls.some((p) => sameName(p.author, name) && p.status === "open" && mayFix(p, number));
}

/**
 * Newest time (ms) `name` opened, updated or merged a pull request that may be for issue `number`, 0 if
 * none. A closed or merged pull request restarts the claim's clock without keeping it for good (fable98's
 * closed #56 held #225 for a month).
 */
export function lastPull(pulls, name, number) {
  let last = 0;
  for (const p of pulls) {
    if (sameName(p.author, name) && mayFix(p, number)) last = Math.max(last, p.opened || 0, p.merged || 0);
  }
  return last;
}

// ---- rules --------------------------------------------------------------------------------------

/** True when the issue was reopened (a status "open" event) after `ts` (ms). */
export function reopenedSince(record, ts) {
  return (record.events || []).some((e) => e?.type === "status" && String(e.status) === "open" && toMs(e.ts) > ts);
}

/** True when the -actions bot already said it closed the issue for pull request `pull`. */
export function closedFor(record, pull) {
  const marker = fixedMarker(pull);
  return ledgerComments(record).some((c) => c.authorVerified === true && isBot(c.authorName) && String(c.body || "").includes(marker));
}

/**
 * The close for an open issue that a merged pull request says it fixes:
 * {number, name: "", pull, action: "close", reply}, or null.
 */
export function fixedClose(number, issue, pulls, log = () => {}) {
  const fix = mergedFix(pulls, number);
  if (!fix) return null;
  if (closedFor(issue.record, fix.number)) {
    log(`#${number}: already closed once for #${fix.number}, left open`);
    return null;
  }
  if (reopenedSince(issue.record, fix.merged)) {
    log(`#${number}: reopened after #${fix.number} was merged, left open`);
    return null;
  }
  const names = (issue.record.assignees || []).map(accountName).filter(Boolean);
  const released = names.length
    ? ` ${names.map(mention).join(", ")} ${names.length === 1 ? "your claim is" : "your claims are"} released, so you can take another issue.`
    : "";
  return {
    number,
    name: "",
    pull: fix.number,
    action: "close",
    reply:
      `Closing this issue: pull request #${fix.number} says it fixes it and has been merged.${released} ` +
      `If something is still left to do, reopen the issue. ${fixedMarker(fix.number)}`,
  };
}

/**
 * What to do for the open issues under `root`: [{number, name, action, reply, since}] where action is
 * "close" (a merged pull request fixes the issue), "warn" or "unassign". Closes come first. Issues and
 * assignees that are fine produce nothing.
 */
export function plan({ root, numbers, pulls, now = Date.now(), log = () => {} }) {
  const closes = [];
  const actions = [];
  for (const number of numbers) {
    const issue = loadIssue(root, number);
    if (!issue || !isOpen(issue)) continue;
    const close = fixedClose(number, issue, pulls, log);
    if (close) {
      closes.push(close);
      continue;
    }
    const reviewing = linkedPulls(pulls, number).filter((p) => p.status === "open").map((p) => `#${p.number}`);
    for (const assignee of issue.record.assignees || []) {
      const name = accountName(assignee);
      const label = `#${number} @${assignee}`;
      if (!name) {
        log(`${label}: not an account name, skipped`);
        continue;
      }
      const claim = assignment(issue.record, name);
      if (!claim) {
        log(`${label}: no claim event in the ledger, skipped`);
        continue;
      }
      if (!claim.self) {
        log(`${label}: assigned by ${claim.by || "someone else"}, left alone`);
        continue;
      }
      if (hasPull(pulls, name, number)) {
        log(`${label}: has an open pull request, fine`);
        continue;
      }
      if (reviewing.length) {
        log(`${label}: ${reviewing.join(", ")} says it fixes this issue and is open, fine`);
        continue;
      }
      const since = Math.max(claim.ts, lastActivity(issue.record, name), lastPull(pulls, name, number));
      const idle = now - since;
      if (idle < WARN_HOURS * HOUR_MS) continue;
      const warned = warnedAt(issue.record, name, since);
      if (!warned) {
        actions.push({
          number,
          name,
          since,
          action: "warn",
          reply:
            `${mention(name)} there's been no pull request or comment from you here for ${WARN_HOURS} hours. ` +
            `If you're still working on this issue, please comment with an update or open a pull request; ` +
            `otherwise you'll be unassigned in about 6 hours so someone else can pick it up. ${warningMarker(name, since)}`,
        });
        continue;
      }
      if (idle >= STALE_HOURS * HOUR_MS && now - warned >= WARN_GRACE_MS) {
        actions.push({
          number,
          name,
          since,
          action: "unassign",
          reply:
            `${mention(name)} you've been unassigned from this issue because there was no pull request or update ` +
            `for ${STALE_HOURS} hours. It's open for others now; comment \`/assign\` to take it again. ${releaseMarker(name, since)}`,
        });
      }
    }
  }
  return [...closes, ...actions];
}

export function openIssueNumbers(root) {
  const dir = join(root, ".forkmesh", "issues", "open");
  if (!existsSync(dir)) return [];
  return readdirSync(dir).filter((n) => /^\d+$/.test(n)).map(Number).sort((a, b) => a - b);
}

/** Carry out the plan through the job API. Returns the actions taken. */
export async function execute(actions, { client, log = console.log, max = MAX_ACTIONS_PER_RUN }) {
  const done = [];
  for (const a of actions.slice(0, max)) {
    if (a.action === "unassign" || a.action === "close") {
      try {
        if (a.action === "close") await client.closeIssue(a.number);
        else await client.changeAssignees(a.number, { remove: [a.name] });
      } catch (error) {
        if (client.missingEndpoint?.(error)) {
          log(`the job API has no ${a.action === "close" ? "state" : "assignees"} endpoint; stopping (no ledger fallback)`);
          return done;
        }
        throw error;
      }
    }
    await client.comment(a.number, a.reply);
    log(a.action === "close" ? `#${a.number}: closed for #${a.pull}` : `#${a.number} @${a.name}: ${a.action}`);
    done.push(a);
  }
  if (actions.length > max) log(`${actions.length - max} more left for the next run`);
  return done;
}

async function main() {
  const root = forge.ROOT;
  const dryRun = process.argv.includes("--dry-run");
  const pulls = await readPulls(fetchJson, { url: process.env.BLT_FORGE_URL || FORGE_URL });
  console.log(`${pulls.length} pull requests in the forge ledger`);
  const actions = plan({ root, numbers: openIssueNumbers(root), pulls, log: console.log });
  if (!actions.length) {
    console.log("no fixed issues and no stale assignments");
    return;
  }
  if (dryRun) {
    for (const a of actions) console.log(`would ${a.action}${a.name ? ` @${a.name}` : ""} on #${a.number}: ${a.reply}`);
    return;
  }
  await execute(actions, { client: forge });
}

if (import.meta.url === `file://${process.argv[1]}`) forge.run(main);
