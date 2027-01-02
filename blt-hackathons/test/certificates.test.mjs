// Run: node --test blt-hackathons/test/certificates.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../public/js/main.js", import.meta.url), "utf8");
const body = src.match(/\n    certificateUrl\(row\) \{([\s\S]*?)\n    \}/)[1];
const url = (row, season = { certificates: true }) =>
    new Function("row", body).call({ config: { slug: "s1", season }, season: { size: 50 } }, row);

test("only people on a finished list get a certificate link", () => {
    assert.equal(url({ username: "Some-One", rank: 50, points: 4 }), "certificates/s1/some-one.jpg");
    assert.equal(url({ username: "a", rank: 51, points: 4 }), "");
    assert.equal(url({ username: "a", rank: 1, points: 0 }), "");
    assert.equal(url({ username: "a", maintainer: true, points: 4 }), "");
    assert.equal(url({ username: "a", rank: 1, points: 4 }, {}), "");
});
