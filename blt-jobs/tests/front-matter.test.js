const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");

const { parseFrontMatter } = require("../scripts/front-matter");

const SCRIPTS = path.join(__dirname, "..", "scripts");

test("YAML front matter and the body are split", () => {
  const { data, content } = parseFrontMatter('---\r\ntitle: "A --- B"\r\ntags: [x, y]\r\ndate: 2026-01-02\r\n---\r\n\r\nBody\n---\nmore\n');
  assert.equal(data.title, "A --- B");
  assert.deepEqual(data.tags, ["x", "y"]);
  assert.ok(data.date instanceof Date);
  assert.equal(content, "\r\nBody\n---\nmore\n");
  assert.deepEqual(parseFrontMatter("# no front matter\n"), { data: {}, content: "# no front matter\n" });
  assert.deepEqual(parseFrontMatter("---\n---\nBody"), { data: {}, content: "Body" });
});

test("every listing in the repository still parses", () => {
  for (const dir of ["jobs", "seekers"]) {
    const full = path.join(__dirname, "..", dir);
    for (const file of fs.readdirSync(full).filter((f) => f.endsWith(".md") && f !== "README.md")) {
      const { data } = parseFrontMatter(fs.readFileSync(path.join(full, file), "utf8"));
      assert.ok(Object.keys(data).length > 0, file);
    }
  }
});

test("other front matter languages are rejected without running them", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "blt-jobs-fm-"));
  const marker = path.join(dir, "ran");
  const code = `require("fs").writeFileSync(${JSON.stringify(marker)}, "x")`;
  for (const fence of ["---js", "---javascript", "--- js", "---json"]) {
    const source = `${fence}\n${code}\n---\nBody\n`;
    assert.throws(() => parseFrontMatter(source), /front matter must be YAML/);
    const file = path.join(dir, "job.md");
    fs.writeFileSync(file, source);
    assert.notEqual(spawnSync(process.execPath, [path.join(SCRIPTS, "check-duplicate.js"), file]).status, 0);
  }
  assert.throws(() => parseFrontMatter("---\nx: !!js/function 'function () {}'\n---\n"));
  assert.equal(fs.existsSync(marker), false);
});
