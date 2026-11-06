import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const src = readFileSync(new URL("../public/dashboard.js", import.meta.url), "utf8");
const pick = (name) => src.match(new RegExp(`function ${name}\\([^)]*\\) \\{[\\s\\S]*?\\n\\}`))[0];
const { filled, escapeHtml, httpsUrl, renderGitHubStats, renderHeader } = new Function(
  `${pick("filled")}\n${pick("escapeHtml")}\n${pick("httpsUrl")}\n${pick("renderGitHubStats")}\n${pick("renderHeader")}\nreturn { filled, escapeHtml, httpsUrl, renderGitHubStats, renderHeader };`,
)();

test("contribution titles, bodies and links are escaped", () => {
  const els = {};
  globalThis.document = { getElementById: (id) => (els[id] ??= { textContent: "", innerHTML: "" }) };
  globalThis.formatDate = (d) => String(d);
  renderGitHubStats({
    stats: {},
    contributions: [
      { title: "<img src=x onerror=alert(1)>", description: '"><script>alert(2)</script>', date: "2026", url: "javascript:alert(3)" },
      { title: "ok", description: "ok", date: "2026", url: "https://github.com/a/b/pull/1" },
    ],
  });
  const html = els["contribution-list"].innerHTML;
  assert.doesNotMatch(html, /<img|<script|javascript:/);
  assert.match(html, /href="https:\/\/github\.com\/a\/b\/pull\/1"/);
  assert.equal(httpsUrl('https://x.example/" onclick="y'), "");
  assert.equal(escapeHtml("'"), "&#39;");
});
test("anonymous student profile uses fallback values", () => {
  const els = {};

  globalThis.document = {
    getElementById: (id) =>
      (els[id] ??= { textContent: "", innerHTML: "", src: "", alt: "" }),
  };

  renderHeader({
    student: {
      name: "",
      bio: "",
      avatar: "",
      github: "",
      linkedin: "",
      email: "",
      blog: "",
    },
  });

assert.equal(els["student-name"].textContent, "Contributor");
assert.equal(els["student-bio"].textContent, "Open-source contributor");
assert.equal(els["student-avatar"].src, "assets/images/sample-avatar.svg");
assert.equal(els["student-avatar"].alt, "Anonymous Contributor");
assert.equal(els["social-links"].innerHTML, "");
});