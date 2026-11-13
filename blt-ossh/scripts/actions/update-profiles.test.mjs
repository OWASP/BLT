// node --test 'scripts/actions/*.test.mjs'
import { test } from "node:test";
import assert from "node:assert/strict";
import { applyIssues, toProfile, extractCheckboxes, isUnlabelledProfileSubmission } from "./update-profiles.mjs";

const body = [
  "### GitHub Username", "", "octo",
  "### Display Name", "", "_No response_",
  "### Areas of Interest", "", "- [x] Security", "- [ ] Web", "- [X] Rust",
  "### Skills & Technologies", "", "Python, Go ,",
].join("\n");
const issue = (extra = {}) => ({ number: 4, state: "open", body, labels: [{ name: "profile" }], ...extra });

test("profiles are parsed from the issue form", () => {
  const p = toProfile(issue());
  assert.equal(p.github_username, "octo");
  assert.equal(p.display_name, "octo");
  assert.deepEqual(p.interests, ["Security", "Rust"]);
  assert.deepEqual(p.skills, ["Python", "Go"]);
  assert.deepEqual(extractCheckboxes(body, "Missing"), []);
});

test("issues add, keep, update and remove profiles", () => {
  let { profiles, changed } = applyIssues([], new Map([[4, issue()]]));
  assert.equal(changed, true);
  assert.equal(profiles.length, 1);
  ({ changed } = applyIssues(profiles, new Map([[4, issue()]])));
  assert.equal(changed, false);
  ({ profiles, changed } = applyIssues(profiles, new Map([[4, issue({ state: "closed" })]])));
  assert.equal(changed, true);
  assert.equal(profiles.length, 0);
  ({ profiles } = applyIssues([], new Map([[4, issue({ labels: ["other"] })], [5, null]])));
  assert.equal(profiles.length, 0);
});

test("complete Community submissions can receive the profile label", () => {
  const completeBody = [
    "### GitHub Username", "", "octo",
    "### Display Name", "", "Octo Cat",
    "### Bio", "", "Open source contributor",
    "### Skills & Technologies", "", "JavaScript, Python",
  ].join("\n");
  const submission = issue({ title: "[PROFILE] Octo Cat", body: completeBody, labels: [] });
  assert.equal(isUnlabelledProfileSubmission(submission), true);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, state: "closed" }), false);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, title: "[PROFILE]" }), false);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, title: "[PROFILE]Octo Cat" }), false);
  assert.equal(toProfile(submission), null);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, body: completeBody.replace("octo", "") }), false);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, body: completeBody.replace("Open source contributor", "") }), false);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, title: "Unrelated issue" }), false);
  assert.equal(isUnlabelledProfileSubmission({ ...submission, labels: [{ name: "profile" }] }), false);
  assert.equal(toProfile({ ...submission, labels: [{ name: "profile" }] }).github_username, "octo");
});
