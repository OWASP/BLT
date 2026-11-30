import { cronMatches } from "./cron.js";
import { JOBS } from "./jobs.js";
import { STYLES_CSS } from "./styles.js";

export function dueJobs(scheduledTime, jobs = JOBS) {
  const date = new Date(Math.floor(scheduledTime / 60000) * 60000);
  return jobs.filter((job) => cronMatches(job.cron, date));
}

export async function runJob(env, job, scheduledTime) {
  const target = env[job.binding];
  if (!target) return { job: job.name, ok: false, error: `missing binding ${job.binding}` };
  try {
    const response = await target.fetch("https://cron.internal/__scheduled", {
      method: "POST",
      headers: {
        "content-type": "application/json",
        "x-blt-cron-secret": env.CRON_SECRET || "",
      },
      body: JSON.stringify(job.task ? { cron: job.cron, scheduledTime, task: job.task } : { cron: job.cron, scheduledTime }),
    });
    const ok = response.ok;
    if (!ok) console.error(`${job.name}: /__scheduled answered ${response.status}`);
    return { job: job.name, ok, status: response.status };
  } catch (error) {
    console.error(`${job.name}: ${error && error.message}`);
    return { job: job.name, ok: false, error: String(error && error.message) };
  }
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function renderHtml(jobs = JOBS) {
  const rows = jobs.map((job) => `
    <tr>
      <td class="font-mono">${escapeHtml(job.name)}</td>
      <td class="font-mono text-muted">${escapeHtml(job.binding)}</td>
      <td class="font-mono text-primary">${escapeHtml(job.cron)}</td>
      <td>${job.task ? escapeHtml(job.task) : '<span class="text-muted">-</span>'}</td>
    </tr>
  `).join("");

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>BLT-Cron · Central Job Scheduler</title>
  <meta name="description" content="Central scheduled job runner for OWASP BLT Workers." />
  <link rel="icon" href="https://owaspblt.org/favicon.ico" />
  <script src="https://owaspblt.org/_shared/blt-nav.js" defer></script>
  <link rel="stylesheet" href="/styles.css" />
</head>
<body>
  <blt-nav project="blt-cron" name="Cron" data-sticky>
    <a href="#jobs">Scheduled Jobs</a>
    <a href="/health">Health API</a>
    <a href="https://git.owaspblt.org/BLT/issues?label=blt-cron" target="_blank" rel="noopener noreferrer">Issues</a>
    <a href="https://git.owaspblt.org/BLT/tree/main/blt-cron" slot="actions" data-primary target="_blank" rel="noopener noreferrer">Contribute</a>
  </blt-nav>

  <main>
    <header class="header">
      <div class="badge">
        <span class="badge-dot"></span>
        Cloudflare Workers Cron Dispatcher
      </div>
      <h1>OWASP BLT <span>Cron</span></h1>
      <p class="lead">
        Central scheduler that holds the account&#039;s cron trigger (<code>* * * * *</code>) and dispatches scheduled events to all BLT Workers on their individual schedules.
      </p>
    </header>

    <section class="grid">
      <div class="card">
        <div class="card-title">Configured Jobs</div>
        <div class="card-value">${jobs.length}</div>
        <div class="card-subtitle">Active across BLT workers</div>
      </div>
      <div class="card">
        <div class="card-title">Cron Trigger</div>
        <div class="card-value">Every minute</div>
        <div class="card-subtitle">UTC minute alignment</div>
      </div>
      <div class="card">
        <div class="card-title">Health Endpoint</div>
        <div class="card-value font-mono">/health</div>
        <div class="card-subtitle"><a href="/health">Inspect /health JSON</a></div>
      </div>
    </section>

    <section id="jobs" class="table-container">
      <div class="table-header">
        <h2>Scheduled Jobs</h2>
        <span>UTC Schedule</span>
      </div>
      <div class="overflow-x">
        <table>
          <thead>
            <tr>
              <th>Job</th>
              <th>Service Binding</th>
              <th>Cron Expression</th>
              <th>Task</th>
            </tr>
          </thead>
          <tbody>
            ${rows}
          </tbody>
        </table>
      </div>
    </section>
  </main>

  <footer>
    <div class="footer-wrap">
      <div>OWASP BLT · Licensed under <a href="https://www.gnu.org/licenses/agpl-3.0.html" target="_blank" rel="noopener noreferrer">AGPL-3.0</a></div>
      <div><a href="https://waypoint.owaspblt.org/">Waypoint</a> · <a href="https://git.owaspblt.org/BLT">Source Code</a></div>
    </div>
  </footer>
</body>
</html>`;
}

export default {
  async scheduled(controller, env, ctx) {
    const jobs = dueJobs(controller.scheduledTime);
    ctx.waitUntil(Promise.all(jobs.map((job) => runJob(env, job, controller.scheduledTime))));
  },

  async fetch(request) {
    const url = new URL(request.url);

    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", {
        status: 405,
        headers: { allow: "GET, HEAD" },
      });
    }

    if (url.pathname === "/health") {
      return Response.json({ ok: true, jobs: JOBS.map(({ name, cron, task }) => ({ name, cron, task })) });
    }

    if (url.pathname === "/styles.css") {
      return new Response(STYLES_CSS, {
        status: 200,
        headers: {
          "content-type": "text/css; charset=utf-8",
          "x-content-type-options": "nosniff",
          "cache-control": "public, max-age=300",
        },
      });
    }

    if (url.pathname === "/" || url.pathname === "/index.html") {
      return new Response(renderHtml(), {
        status: 200,
        headers: {
          "content-type": "text/html; charset=utf-8",
          "x-content-type-options": "nosniff",
          "content-security-policy": "default-src 'self' https://owaspblt.org; script-src 'self' https://owaspblt.org https://git.owaspblt.org; connect-src 'self' https://git.owaspblt.org; style-src 'self'; img-src 'self' https://owaspblt.org data:;",
          "cache-control": "public, max-age=300",
        },
      });
    }

    return new Response("Not found", { status: 404 });
  },
};
