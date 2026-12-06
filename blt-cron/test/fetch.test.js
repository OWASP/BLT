import assert from "node:assert/strict";
import test from "node:test";
import worker, { escapeHtml, renderHtml } from "../src/index.js";

test("fetch / returns HTML dashboard with blt-nav top bar and strict security headers", async () => {
  const req = new Request("https://cron.owaspblt.org/");
  const res = await worker.fetch(req);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/html/);
  assert.equal(res.headers.get("x-content-type-options"), "nosniff");
  const csp = res.headers.get("content-security-policy");
  assert.ok(csp.includes("default-src 'self' https://owaspblt.org"));
  assert.ok(csp.includes("script-src 'self' https://owaspblt.org"));
  assert.ok(csp.includes("style-src 'self'"));
  assert.ok(!csp.includes("'unsafe-inline'"), "CSP must not permit unsafe-inline");

  const html = await res.text();
  assert.ok(html.includes("<!doctype html>"));
  assert.ok(html.includes('<blt-nav project="blt-cron" name="Cron"'));
  assert.ok(html.includes("https://owaspblt.org/_shared/blt-nav.js"));
  assert.ok(!html.includes("cdn.tailwindcss.com"), "must not load third-party runtime CDN script");
  assert.ok(html.includes('<link rel="stylesheet" href="/styles.css" />'));
  assert.ok(!html.includes("<style>"));
  assert.ok(html.includes("blt-pool-leaderboard"));
});

test("fetch /styles.css returns CSS stylesheet", async () => {
  const req = new Request("https://cron.owaspblt.org/styles.css");
  const res = await worker.fetch(req);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/css/);
  assert.equal(res.headers.get("x-content-type-options"), "nosniff");
  const css = await res.text();
  assert.ok(css.includes("--primary: #dc2626"));
});

test("fetch /index.html returns HTML dashboard identically", async () => {
  const req = new Request("https://cron.owaspblt.org/index.html");
  const res = await worker.fetch(req);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/html/);
  const html = await res.text();
  assert.ok(html.includes('<blt-nav project="blt-cron" name="Cron"'));
});

test("fetch /health returns JSON with jobs list", async () => {
  const req = new Request("https://cron.owaspblt.org/health");
  const res = await worker.fetch(req);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /application\/json/);
  const data = await res.json();
  assert.equal(data.ok, true);
  assert.ok(Array.isArray(data.jobs));
  assert.ok(data.jobs.length > 0);
});

test("fetch rejects non-GET/HEAD methods with 405 Method Not Allowed", async () => {
  for (const path of ["/", "/index.html", "/health", "/other"]) {
    const req = new Request(`https://cron.owaspblt.org${path}`, { method: "POST" });
    const res = await worker.fetch(req);
    assert.equal(res.status, 405);
    assert.equal(res.headers.get("allow"), "GET, HEAD");
  }
});

test("fetch HEAD / returns 200 with headers and empty body", async () => {
  const req = new Request("https://cron.owaspblt.org/", { method: "HEAD" });
  const res = await worker.fetch(req);
  assert.equal(res.status, 200);
  assert.match(res.headers.get("content-type"), /text\/html/);
});

test("fetch unknown route returns 404", async () => {
  const req = new Request("https://cron.owaspblt.org/nonexistent");
  const res = await worker.fetch(req);
  assert.equal(res.status, 404);
});

test("escapeHtml prevents XSS by escaping special characters", () => {
  assert.equal(escapeHtml('<script>alert("xss")</script>'), "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;");
  assert.equal(escapeHtml("Tom & Jerry's"), "Tom &amp; Jerry&#039;s");
  assert.equal(escapeHtml(null), "");
  assert.equal(escapeHtml(undefined), "");
});

test("renderHtml safely escapes dynamic job metadata", () => {
  const maliciousJobs = [
    {
      name: '<img src=x onerror="alert(1)">',
      binding: 'BINDING"><script>',
      cron: '*/5 * * * *',
      task: 'task\'"><svg onload=alert(2)>',
    },
  ];
  const html = renderHtml(maliciousJobs);
  assert.ok(!html.includes("<script>"));
  assert.ok(!html.includes("<svg"));
  assert.ok(html.includes("&lt;img src=x"));
  assert.ok(html.includes("BINDING&quot;&gt;&lt;script&gt;"));
  assert.ok(html.includes("task&#039;&quot;&gt;&lt;svg"));
});

test("renderHtml handles empty jobs list cleanly", () => {
  const html = renderHtml([]);
  assert.ok(html.includes("Configured Jobs"));
  assert.ok(html.includes("0</div>"));
});
