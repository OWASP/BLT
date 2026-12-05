export const STYLES_CSS = `:root {
  --bg: #f9fafb;
  --card-bg: #ffffff;
  --border: #e5e7eb;
  --text: #111827;
  --text-muted: #6b7280;
  --primary: #dc2626;
  --primary-hover: #b91c1c;
  --pill-bg: #fee2e2;
  --pill-text: #991b1b;
  --table-header: #f3f4f6;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #111827;
    --card-bg: #1f2937;
    --border: #374151;
    --text: #f9fafb;
    --text-muted: #9ca3af;
    --primary: #ef4444;
    --primary-hover: #dc2626;
    --pill-bg: rgba(220, 38, 38, 0.2);
    --pill-text: #f87171;
    --table-header: rgba(17, 24, 39, 0.6);
  }
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background-color: var(--bg);
  color: var(--text);
  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  line-height: 1.5;
}
blt-nav:not(:defined) { display: block; min-height: 56px; }
main {
  flex: 1;
  width: 100%;
  max-width: 1000px;
  margin: 0 auto;
  padding: 2.5rem 1rem;
}
.header { text-align: center; margin-bottom: 2.5rem; }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 600;
  background-color: var(--pill-bg);
  color: var(--pill-text);
  margin-bottom: 1rem;
}
.badge-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 9999px;
  background-color: var(--primary);
}
h1 {
  font-size: 2.25rem;
  font-weight: 800;
  letter-spacing: -0.025em;
}
h1 span { color: var(--primary); }
.lead {
  margin-top: 0.75rem;
  font-size: 1.125rem;
  color: var(--text-muted);
  max-width: 650px;
  margin-left: auto;
  margin-right: auto;
}
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
  padding: 0.125rem 0.375rem;
  border-radius: 0.25rem;
  background-color: var(--table-header);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1rem;
  margin-bottom: 2rem;
}
.card {
  background-color: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  padding: 1.25rem;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
}
.card-title { font-size: 0.875rem; font-weight: 500; color: var(--text-muted); }
.card-value { font-size: 1.5rem; font-weight: 700; margin-top: 0.5rem; }
.card-subtitle { font-size: 0.75rem; color: var(--text-muted); margin-top: 0.25rem; }
.card-subtitle a { color: var(--primary); text-decoration: none; }
.card-subtitle a:hover { text-decoration: underline; }
.table-container {
  background-color: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  overflow: hidden;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
}
.table-header {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.table-header h2 { font-size: 1.125rem; font-weight: 700; }
.table-header span { font-size: 0.75rem; color: var(--text-muted); }
.overflow-x { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; text-align: left; font-size: 0.875rem; }
th {
  background-color: var(--table-header);
  color: var(--text-muted);
  font-weight: 600;
  text-transform: uppercase;
  font-size: 0.75rem;
  padding: 0.75rem 1.5rem;
  border-bottom: 1px solid var(--border);
}
td { padding: 0.875rem 1.5rem; border-bottom: 1px solid var(--border); }
tr:last-child td { border-bottom: none; }
.font-mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
.text-primary { color: var(--primary); font-weight: 600; }
.text-muted { color: var(--text-muted); }
footer {
  border-top: 1px solid var(--border);
  padding: 1.5rem 1rem;
  text-align: center;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: auto;
}
footer a { color: inherit; text-decoration: underline; }
footer a:hover { color: var(--primary); }
.footer-wrap {
  max-width: 1000px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  align-items: center;
  justify-content: space-between;
}
@media (min-width: 640px) {
  .footer-wrap { flex-direction: row; }
}`;
