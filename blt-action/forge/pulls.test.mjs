// node --test blt-action/forge/
import { test } from "node:test";
import assert from "node:assert/strict";
import * as P from "./pulls.mjs";

test("closingRefs reads Fixes/Closes/Resolves #N the way the forge's Development panel does", () => {
  assert.deepEqual(P.closingRefs("Fixes #78"), [78]);
  assert.deepEqual(P.closingRefs("fixed #1, closes: #2, Resolves issue #3, resolved #2"), [1, 2, 3]);
  assert.deepEqual(P.closingRefs("Close #4\nfix  #5"), [4, 5]);
  assert.deepEqual(P.closingRefs("Fixes [#13](https://git.owaspblt.org/BLT/issues/13)"), [13]);
  assert.deepEqual(P.closingRefs("See #6, fixes OWASP-BLT/BLT#7, prefix#8, refixes #9, fixes #0"), []);
  assert.deepEqual(P.closingRefs("```\nFixes #10\n```\n`fixes #11` and fixes #12"), [12]);
});

test("parsePullFile splits the front matter from the description", () => {
  assert.deepEqual(P.parsePullFile("---\ntitle: a: b\nstatus: open\n---\n\nFixes #3\n---\nmore"), {
    meta: { title: "a: b", status: "open" },
    body: "\nFixes #3\n---\nmore",
  });
  assert.deepEqual(P.parsePullFile("no front matter"), { meta: {}, body: "" });
  assert.deepEqual(P.parsePullFile("---\nstatus: open\n"), { meta: {}, body: "" }, "unterminated");
});

test("inReview and mergedFix", () => {
  const pulls = [
    { number: 1, author: "Alice", status: "open", issues: [5], merged: 0, base: "main" },
    { number: 2, author: "bob", status: "merged", issues: [5, 6], merged: 10, base: "main" },
    { number: 3, author: "bob", status: "merged", issues: [6], merged: 20, base: "main" },
    { number: 4, author: "bob", status: "merged", issues: [7], merged: 30, base: "release" },
    { number: 5, author: "bob", status: "closed", issues: [8], merged: 0, base: "main" },
  ];
  assert.equal(P.inReview(pulls, 5, "alice"), true);
  assert.equal(P.inReview(pulls, 5, "bob"), false, "bob's is merged, not in review");
  assert.equal(P.inReview(pulls, 6, "alice"), false);
  assert.equal(P.mergedFix(pulls, 5).number, 2);
  assert.equal(P.mergedFix(pulls, 6).number, 3, "the newest merge");
  assert.equal(P.mergedFix(pulls, 7), null, "not into main");
  assert.equal(P.mergedFix(pulls, 8), null);
  assert.equal(P.mergedFix(null, 8), null);
});
