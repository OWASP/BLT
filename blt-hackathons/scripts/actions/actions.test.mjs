// node --test 'scripts/actions/*.test.mjs'
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { spawnSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { buildEntry, insertEntry, extractField, isGitlabUrl } from "./create-hackathon.mjs";
import { addSponsor } from "./process-sponsor.mjs";
import { isApproval, requireApproval } from "./approval.mjs";

const CONFIG = readFileSync(new URL("../../public/js/hackathons-config.js", import.meta.url), "utf8");
const load = (src) => JSON.parse(JSON.stringify(vm.runInNewContext(src + "\nHACKATHONS_CONFIG", {})));

const form = (fields) => Object.entries(fields).map(([k, v]) => `### ${k}\n\n${v}`).join("\n\n");
const HACKATHON = {
  "Hackathon Name": "Test Hack",
  "Slug (URL identifier)": "test-hack-2099",
  Description: "A `test` hackathon.",
  "Start Date & Time (ISO 8601)": "2099-01-01T00:00:00Z",
  "End Date & Time (ISO 8601)": "2099-01-31T23:59:59Z",
  "Banner Image": "![b](https://example.org/b.png)",
  "Source Control Provider": "GitHub",
  "GitHub Organization (optional)": "OWASP-BLT",
  "Repositories (one per line, optional)": "OWASP-BLT/BLT\nOWASP-BLT/BLT-Jobs",
  "Prizes JSON (optional)": "not json",
};

test("extractField reads issue form sections", () => {
  assert.equal(extractField(form(HACKATHON), "Hackathon Name"), "Test Hack");
});

test("a valid hackathon form is inserted first and the config still evaluates", () => {
  const built = buildEntry(form(HACKATHON));
  assert.equal(built.slug, "test-hack-2099");
  assert.match(built.prizesWarning, /could not be parsed/);
  const { config } = insertEntry(CONFIG, built.slug, built.entry);
  const first = load(config).hackathons[0];
  assert.equal(first.slug, "test-hack-2099");
  assert.equal(first.github.organization, "OWASP-BLT");
  assert.deepEqual(first.github.repositories, ["OWASP-BLT/BLT", "OWASP-BLT/BLT-Jobs"]);
  assert.equal(first.bannerImage, "https://example.org/b.png");
  assert.equal(load(config).hackathons.length, load(CONFIG).hackathons.length + 1);
  assert.match(insertEntry(config, built.slug, built.entry).error, /already exists/);
});

test("invalid forms are rejected with a comment", () => {
  const { Description, ...noDescription } = HACKATHON;
  assert.match(buildEntry(form(noDescription)).error, /Description/);
  assert.match(buildEntry(form({ ...HACKATHON, "Slug (URL identifier)": "Bad Slug" })).error, /invalid/);
  assert.match(buildEntry(form({ ...HACKATHON, "End Date & Time (ISO 8601)": "2098-01-01T00:00:00Z" })).error, /must be after/);
});

test("a sponsor is appended to the matching hackathon", () => {
  const target = load(CONFIG).hackathons[0];
  const body = `**Hackathon:** ${target.name}\n**Sponsor Name / Company:** ACME\n**Website:** https://acme.example\n**Sponsorship Amount:** $100\n`;
  const result = addSponsor(CONFIG, body);
  assert.equal(result.slug, target.slug);
  const sponsors = load(result.config).hackathons.find((h) => h.slug === target.slug).sponsors;
  assert.deepEqual(sponsors.at(-1), { name: "ACME", website: "https://acme.example", amount: "$100", level: "partner", logo: "" });
  assert.match(addSponsor(CONFIG, "**Hackathon:** nope-nothing-matches\n**Sponsor Name / Company:** A\n**Sponsorship Amount:** 1").error, /No hackathon found/);
  assert.match(addSponsor(CONFIG, "").error, /missing/);
});

test("issue text cannot break out of the config's string literals", () => {
  globalThis.__pwned = false;
  const payloads = [
    "${globalThis.__pwned = true}",
    "\\`, pwned: (globalThis.__pwned = true), x: `",
    "\"; globalThis.__pwned = true; \"",
  ];
  for (const payload of payloads) {
    const built = buildEntry(form({ ...HACKATHON, Description: payload, "Rules (optional)": payload }));
    const { config } = insertEntry(CONFIG, built.slug, built.entry);
    const first = vm.runInNewContext(config + "\nHACKATHONS_CONFIG", { globalThis: {} }).hackathons[0];
    assert.equal(first.description, payload);
    assert.equal(first.pwned, undefined);
    // Evaluated the way scripts/parse_hackathons_config.js does it.
    const parsed = eval(`${config}\nHACKATHONS_CONFIG`).hackathons[0];
    assert.equal(parsed.description, payload);
  }
  assert.equal(globalThis.__pwned, false);
});

test("replacement patterns in the form stay text", () => {
  const payload = "$& $` $' $1 $$ ${x}";
  const built = buildEntry(form({ ...HACKATHON, Description: payload, "Rules (optional)": payload }));
  const { config } = insertEntry(CONFIG, built.slug, built.entry);
  const [first, ...rest] = load(config).hackathons;
  assert.equal(first.description, payload);
  assert.equal(first.rules, payload);
  assert.deepEqual(rest, load(CONFIG).hackathons);

  const target = load(CONFIG).hackathons[0];
  const body = `**Hackathon:** ${target.name}\n**Sponsor Name / Company:** ${payload}\n**Sponsorship Amount:** ${payload}\n`;
  const expected = load(CONFIG);
  expected.hackathons[0].sponsors.push({ name: payload, website: "", amount: payload, level: "partner", logo: "" });
  assert.deepEqual(load(addSponsor(CONFIG, body).config), expected);
});

test("a sponsor is added next to names with brackets, and only to its own hackathon", () => {
  const config = `const HACKATHONS_CONFIG = { hackathons: [
    { slug: "a", name: "A", description: "sponsors: [ slug: 'b' ]", sponsors: [{ name: "x ] y" }] },
    { slug: "b", name: "B", sponsors: [ /* none ] yet */ ] },
  ] };`;
  const add = (src, hackathon, name) => addSponsor(src, `**Hackathon:** ${hackathon}\n**Sponsor Name / Company:** ${name}\n**Sponsorship Amount:** 1\n`).config;
  const names = (src) => load(src).hackathons.map((h) => h.sponsors.map((s) => s.name));
  const once = add(config, "A", "] }, {");
  assert.deepEqual(names(once), [["x ] y", "] }, {"], []]);
  assert.deepEqual(names(add(add(once, "A", "Z"), "B", "W")), [["x ] y", "] }, {", "Z"], ["W"]]);
});

test("a sponsor website must be a web address", () => {
  const body = (website) => `**Hackathon:** ${load(CONFIG).hackathons[0].name}\n**Sponsor Name / Company:** A\n**Website:** ${website}\n**Sponsorship Amount:** 1\n`;
  assert.match(addSponsor(CONFIG, body("javascript:alert(1)")).error, /Website/);
  assert.equal(addSponsor(CONFIG, body("https://a.example/x")).error, undefined);
});

test("an entry that would change anything else is refused", () => {
  const entry = '{ slug: "x" }, { slug: "second" }';
  assert.match(insertEntry(CONFIG, "x", entry).error, /more of the config/);
});

test("the GitLab URL must be an https host name", () => {
  for (const url of ["https://gitlab.com", "https://gitlab.example.org/", "https://git.example.org/gitlab"]) assert.ok(isGitlabUrl(url), url);
  for (const url of ["http://gitlab.com", "https://u:p@gitlab.com", "https://127.0.0.1", "https://2130706433", "https://[::1]", "https://localhost",
    "https://db.internal", "https://gitlab.com:8443", "https://gitlab.com?x=1", "gitlab.com", "javascript:1"]) assert.ok(!isGitlabUrl(url), url);
  const gitlab = { ...HACKATHON, "Source Control Provider": "GitLab" };
  assert.match(buildEntry(form({ ...gitlab, "GitLab URL (optional)": "http://evil.example" })).error, /GitLab URL/);
  assert.match(buildEntry(form(gitlab)).entry, /https:\/\/gitlab\.com/);
});

test("only a maintainer's approved label starts the change", async () => {
  const issue = { number: 7, labels: [{ name: "hackathon-creation" }, { name: "approved" }] };
  const said = [];
  const say = async (n, text) => said.push([n, text]);
  assert.equal(await requireApproval({ action: "opened", issue }, say), false);
  assert.equal(said.length, 1);
  assert.match(said[0][1], /maintainer will review/);
  for (const event of [{}, { action: "edited", issue }, { action: "labeled", issue }, { action: "labeled", label: { name: "bug" }, issue }]) {
    assert.equal(await requireApproval(event, say), false);
  }
  assert.equal(said.length, 1);
  assert.ok(isApproval({ action: "labeled", label: { name: "approved" }, issue }));
});

test("the config parser gives the config no access to the process", () => {
  const dir = mkdtempSync(join(tmpdir(), "hackathons-config-"));
  const parse = (source) => {
    writeFileSync(join(dir, "in.js"), source);
    return spawnSync(process.execPath, [new URL("../parse_hackathons_config.js", import.meta.url).pathname, join(dir, "in.js"), join(dir, "out.json")],
      { encoding: "utf8", env: { PATH: process.env.PATH, GITLAB_TOKEN: "t0ken" } });
  };
  assert.equal(parse(CONFIG).status, 0);
  for (const expression of ["process.env.GITLAB_TOKEN", "require('fs')", "this.constructor.constructor('return process')().env"]) {
    const result = parse(`const HACKATHONS_CONFIG = { hackathons: [], x: ${expression} };`);
    assert.notEqual(result.status, 0, expression);
    assert.doesNotMatch(result.stdout + result.stderr, /t0ken/);
  }
});
