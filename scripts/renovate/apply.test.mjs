// node --test scripts/renovate/apply.test.mjs  (also run by scripts/ci/test.sh scripts)
import assert from "node:assert/strict";
import { createHash, createPublicKey, verify } from "node:crypto";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import * as A from "./apply.mjs";
import * as P from "./forge-pulls.mjs";

const SEED = "11".repeat(32);
const sha256 = (text) => createHash("sha256").update(text, "utf8").digest("hex");
const publicKey = (author) => createPublicKey({ key: { kty: "OKP", crv: "Ed25519", x: author }, format: "jwk" });
// app/src/events.py: verify_pull_event and verify_pull_revision, v2 messages for owasp-blt/BLT.
const verifyPull = (pr) =>
  verify(
    null,
    Buffer.from(`forkmesh-pull-event-v2\nowasp-blt/blt\n${pr.author}\n${pr.ts}\n${sha256([pr.title, pr.base, pr.head, pr.patch, pr.commits].join("\u0000"))}`),
    publicKey(pr.author),
    Buffer.from(pr.sig, "base64url"),
  );
const verifyRevision = (number, ev) =>
  verifyPull(ev) &&
  verify(
    null,
    Buffer.from(`forkmesh-pull-revision-v2\nowasp-blt/blt\n${number}\n${ev.author}\n${ev.ts}\n${ev.sig}`),
    publicKey(ev.author),
    Buffer.from(ev.revisionSig, "base64url"),
  );

const fields = { title: "deps: update x", description: "d", base: "main", head: "renovate/npm-minor", patch: "diff --git a/x b/x\n", commits: "From abc\n", ts: 1800000000, baseOid: "a".repeat(40) };

test("pulls and revisions carry signatures the forge accepts", () => {
  const signer = P.makePullSigner(SEED);
  const pull = signer.pull(fields);
  assert.ok(verifyPull(pull));
  assert.equal(pull.authorName, "blt-renovate");
  assert.equal(pull.aiModel, "None");
  assert.equal(pull.creationBaseOid, "a".repeat(40));
  assert.ok(!verifyPull({ ...pull, patch: "tampered" }));
  const revision = signer.revision(12, { ...fields, ts: fields.ts + 60 });
  assert.ok(verifyRevision(12, revision));
  assert.ok(!verifyRevision(13, revision));
  assert.equal(revision.description, undefined);
  assert.equal(P.makePullSigner(SEED).author, signer.author);
});

test("readBotPulls keeps only the key's pull requests, with head and body", async () => {
  const signer = P.makePullSigner(SEED);
  const getJson = async (url) => {
    const u = new URL(url);
    if (u.pathname.endsWith("/tree")) return { status: 200, data: { entries: [{ name: "3", type: "tree" }, { name: "4", type: "tree" }] } };
    return {
      status: 200,
      data: {
        blobs: {
          ".forkmesh/pulls/3/pull.md": `---\nhead: renovate/npm-minor\nstatus: open\nauthor: ${signer.author}\n---\nbody <!-- m -->`,
          ".forkmesh/pulls/4/pull.md": "---\nhead: renovate/npm-minor\nstatus: open\nauthor: someone-else\n---\n",
        },
      },
    };
  };
  assert.deepEqual(await P.readBotPulls(getJson, signer.author), [{ number: 3, head: "renovate/npm-minor", status: "open", body: "body <!-- m -->" }]);
  assert.deepEqual(await P.readBotPulls(async () => ({ status: 404, data: null }), signer.author), []);
});

const report = {
  repositories: {
    local: {
      packageFiles: {
        npm: [
          {
            packageFile: "blt-a/package.json",
            lockFiles: ["blt-a/package-lock.json"],
            deps: [
              { depName: "left-pad", depType: "dependencies", currentValue: "^1.0.0", lockedVersion: "1.0.0", updates: [{ branchName: "renovate/non-major", newValue: "^1.0.0", newVersion: "1.3.0", updateType: "minor", isLockfileUpdate: true, newVersionAgeInDays: 30 }] },
              { depName: "vite", depType: "devDependencies", currentValue: "^5.4.0", updates: [{ branchName: "renovate/vite-8.x", newValue: "^8.0.0", newVersion: "8.3.5", updateType: "major", newVersionAgeInDays: 10 }] },
              { depName: "fresh", depType: "dependencies", currentValue: "1.0.0", updates: [{ branchName: "renovate/non-major", newValue: "1.1.0", newVersion: "1.1.0", updateType: "minor", newVersionAgeInDays: 1 }] },
            ],
          },
        ],
        pub: [{ packageFile: "app/pubspec.yaml", deps: [{ depName: "intl", currentValue: "^0.19.0", updates: [{ branchName: "renovate/pub-report", newValue: "^0.20.0", newVersion: "0.20.0", updateType: "minor" }] }] }],
      },
    },
  },
};

test("readUpdates flattens the report and drops versions younger than the minimum age", () => {
  const updates = A.readUpdates(report);
  assert.deepEqual(updates.map((u) => [u.depName, u.group, u.lockOnly]), [["left-pad", "non-major", true], ["vite", "vite-8.x", false], ["intl", "pub-report", false]]);
});

test("groups: one per project folder, non-major first, pub/cargo never applied", () => {
  const groups = A.groupUpdates(A.readUpdates(report));
  assert.deepEqual(groups.map((g) => [g.head, g.applicable]), [["renovate/app-pub-report", false], ["renovate/blt-a-non-major", true], ["renovate/blt-a-vite-8.x", true]]
    .sort((a, b) => (a[0].endsWith("non-major") ? -1 : b[0].endsWith("non-major") ? 1 : a[0].localeCompare(b[0]))));
  assert.equal(A.pullTitle(groups[0]), "deps(blt-a): update non-major dependencies");
  assert.equal(A.pullTitle(groups[2]), "deps(blt-a): update vite to 8.3.5");
  const two = A.groupUpdates([
    { ...A.readUpdates(report)[0], packageFile: "blt-b/web/package.json" },
    ...A.readUpdates(report),
  ]);
  assert.deepEqual(two.filter((g) => g.kind === "non-major").map((g) => [g.head, g.folder]), [["renovate/blt-a-non-major", "blt-a"], ["renovate/blt-b-non-major", "blt-b"]]);
});

const wrangler = (packageFile, manager, extra = {}) => ({
  manager, packageFile, lockFiles: [], depType: "", depName: "wrangler", currentValue: "4.165.0", currentVersion: "4.165.0",
  newValue: "4.169.1", newVersion: "4.169.1", updateType: "minor", lockOnly: false, replaceString: "", group: "wrangler", ...extra,
});

test("wrangler is one group across folders and comes first; the deploy pin is applied", () => {
  const groups = A.groupUpdates([
    { ...A.readUpdates(report)[0] },
    wrangler("blt-x/package.json", "npm", { currentValue: "^4.100.0", newValue: "^4.169.1" }),
    wrangler("scripts/deploy.sh", "regex", { replaceString: "npx --yes wrangler@4.165.0" }),
  ]);
  assert.deepEqual(groups.map((g) => g.head), ["renovate/wrangler", "renovate/blt-a-non-major"]);
  assert.equal(groups[0].applicable, true);
  assert.equal(groups[0].updates.length, 2);
  assert.equal(A.pullTitle(groups[0]), "deps: update wrangler");
});

test("regex pins: only the matched text changes", () => {
  const sh = 'X=1\nWRANGLER="${WRANGLER:-npx --yes wrangler@4.165.0}"\nnpx --yes wrangler@4.165.0 whoami\n';
  const u = { replaceString: "npx --yes wrangler@4.165.0", currentValue: "4.165.0", newValue: "4.169.1" };
  const once = A.updateRegexMatch(sh, u);
  assert.equal(once, sh.replace("wrangler@4.165.0}", "wrangler@4.169.1}"));
  assert.equal(A.updateRegexMatch(once, u), sh.replaceAll("4.165.0", "4.169.1"));
  assert.equal(A.updateRegexMatch(sh, { ...u, replaceString: "npx --yes wrangler@4.1.0" }), null);
  assert.equal(A.updateRegexMatch("a $& b wrangler@1.0.0", { replaceString: "wrangler@1.0.0", currentValue: "1.0.0", newValue: "$&" }), "a $& b wrangler@$&");
});

test("blt-action's bundled dependencies are listed with the reason, never applied", () => {
  const core = { ...A.readUpdates(report)[0], depName: "@actions/core", packageFile: "blt-action/package.json", group: "major-dist-report", updateType: "major" };
  const [group] = A.groupUpdates([core]);
  assert.equal(group.head, "renovate/blt-action-major-dist-report");
  assert.equal(group.applicable, false);
  const steps = A.plan([group], []);
  assert.equal(steps[0].action, "report");
  assert.match(A.dashboardBody(steps), /@actions\/core .*major; bundled into blt-action\/dist/);
});

test("open pull requests of groups no longer proposed are listed on the dashboard", () => {
  const groups = A.groupUpdates(A.readUpdates(report));
  const pulls = [
    { number: 82, head: "renovate/npm-minor", status: "open", body: "" },
    { number: 70, head: "renovate/python-minor", status: "closed", body: "" },
    { number: 90, head: "renovate/blt-a-non-major", status: "open", body: "" },
  ];
  assert.deepEqual(A.strayPulls(groups, pulls).map((p) => p.number), [82]);
  const dash = A.dashboardBody(A.plan(groups, pulls, { max: 3 }), { stray: A.strayPulls(groups, pulls), max: 3, url: "https://forge.test" });
  assert.match(dash, /No longer proposed[^]*\[#82\]\(https:\/\/forge\.test\/BLT\/pulls\/82\) `renovate\/npm-minor`/);
  assert.match(dash, /At most 3 update pull requests/);
});

test("readSettings takes prConcurrentLimit and labels from renovate.json", () => {
  const dir = mkdtempSync(join(tmpdir(), "renovate-settings-"));
  assert.deepEqual(A.readSettings(dir), { max: A.MAX_OPEN_PULLS, labels: A.DASHBOARD_LABELS });
  writeFileSync(join(dir, "renovate.json"), JSON.stringify({ prConcurrentLimit: 2, labels: ["dependencies", "renovate"] }));
  assert.deepEqual(A.readSettings(dir), { max: 2, labels: ["dependencies", "renovate"] });
  writeFileSync(join(dir, "renovate.json"), JSON.stringify({ prConcurrentLimit: 0 }));
  assert.equal(A.readSettings(dir).max, A.MAX_OPEN_PULLS);
});

test("plan: keeps open pull requests, opens up to the cap, revises changed ones", () => {
  const groups = A.groupUpdates(A.readUpdates(report));
  const [npm, pub, vite] = groups;
  const open = [{ number: 7, head: "renovate/blt-a-non-major", status: "open", body: `x ${A.pullMarker(npm)}` }];
  assert.deepEqual(A.plan(groups, open).map((s) => s.action), ["current", "report", "open"]);
  assert.deepEqual(A.plan(groups, [{ ...open[0], body: "old" }], { max: 1 }).map((s) => s.action), ["update", "report", "wait"]);
  assert.equal(A.plan([vite], [], { max: 0 })[0].action, "wait");
  const closed = [{ number: 8, head: "renovate/blt-a-vite-8.x", status: "closed", body: A.pullMarker(vite) }];
  assert.equal(A.plan([vite], closed)[0].action, "declined");
  assert.equal(A.plan([vite], [{ ...closed[0], body: "older versions" }])[0].action, "open");
  assert.notEqual(A.groupKey(npm), A.groupKey(vite));
  assert.equal(pub.applicable, false);
});

test("package.json: only the named dependency's exact value changes", () => {
  const text = '{\n  "dependencies": {\n    "a": "^1.0.0"\n  },\n  "devDependencies": {\n    "vite": "^5.4.0"\n  }\n}\n';
  assert.equal(
    A.updatePackageJson(text, { depType: "devDependencies", depName: "vite", currentValue: "^5.4.0", newValue: "^8.0.0" }),
    text.replace("^5.4.0", "^8.0.0"),
  );
  assert.equal(A.updatePackageJson(text, { depType: "dependencies", depName: "vite", currentValue: "^5.4.0", newValue: "^8.0.0" }), null);
});

test("Python requirements: names match per PEP 503, extras and markers stay", () => {
  const u = { depName: "Django-Filter", currentValue: ">=25.2,<26", newValue: ">=26.2,<27" };
  assert.equal(A.updateRequirement('django_filter[x] >=25.2,<26 ; python_version>"3"', u), 'django_filter[x] >=26.2,<27 ; python_version>"3"');
  assert.equal(A.updateRequirement("django-filters>=25.2,<26", u), null);
  const toml = '[project]\ndependencies = [\n  "django-filter>=25.2,<26",\n  "django>=5.2,<6",\n]\n';
  assert.equal(A.updatePyproject(toml, u), toml.replace(">=25.2,<26", ">=26.2,<27"));
  const req = "# pinned\nrequests==2.32.4\nPyYAML==6.0.1  # yaml\n";
  assert.equal(A.updateRequirementsTxt(req, { depName: "pyyaml", currentValue: "==6.0.1", newValue: "==6.0.3" }), req.replace("6.0.1", "6.0.3"));
  assert.equal(A.updateRequirementsTxt(req, { depName: "flask", currentValue: "==1", newValue: "==2" }), null);
});

test("descriptions and the dashboard keep manifest text inert", () => {
  const groups = A.groupUpdates(A.readUpdates(report));
  const body = A.pullDescription(groups[0]);
  assert.match(body, /AI model: None/);
  assert.match(body, /<!-- blt-renovate:renovate\/blt-a-non-major:[0-9a-f]{16} -->$/);
  assert.match(body, /`1\.0\.0` → `1\.3\.0` \(lockfile\)/);
  const steps = A.plan(groups, []);
  steps[0].number = 9;
  const dash = A.dashboardBody(steps, { problems: ["x"], url: "https://forge.test" });
  assert.match(dash, /\[#9\]\(https:\/\/forge\.test\/BLT\/pulls\/9\)/);
  assert.match(dash, /Listed only/);
  assert.equal(A.dashboardMarker(dash), A.dashboardMarker(dash));
  const evil = A.groupUpdates([{ ...A.readUpdates(report)[1], depName: "<img src=x>", group: "x" }]);
  assert.doesNotMatch(A.pullDescription(evil[0]), /<img/);
});
