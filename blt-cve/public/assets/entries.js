const entriesEl = document.querySelector("#entries");
const summaryEl = document.querySelector("#entry-summary");

function severityClass(score) {
  if (score >= 9) return "critical";
  if (score >= 7) return "high";
  if (score >= 4) return "medium";
  return "low";
}

function formatDate(value) {
  if (!value) return "Unpublished";
  const date = new Date(value);
  // Never echo the raw value: it comes from a submitted registry entry.
  if (Number.isNaN(date.getTime())) return "Unpublished";
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

fetch("/feed.json")
  .then((response) => {
    if (!response.ok) throw new Error("Feed request failed");
    return response.json();
  })
  .then((feed) => {
    const items = Array.isArray(feed.items) ? feed.items : [];
    summaryEl.textContent = `${feed.count ?? items.length} published entr${
      (feed.count ?? items.length) === 1 ? "y" : "ies"
    }, last updated ${formatDate(feed.updated)}.`;

    if (!items.length) {
      entriesEl.innerHTML = '<p class="muted empty">No entries have been published yet.</p>';
      return;
    }

    // Titles and ids come from submitted registry entries: escape before innerHTML.
    const escHtml = (value) =>
      String(value == null ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");

    entriesEl.innerHTML = items
      .map((item) => {
        const url = new URL(item.url, window.location.origin);
        const score = Number(item.severity);
        const label = Number.isFinite(score) ? score.toFixed(1) : "N/A";
        return `
          <article class="entry">
            <div>
              <h3><a href="${escHtml(url.pathname)}">${escHtml(item.id)}</a></h3>
              <p class="muted date">Published ${escHtml(formatDate(item.published))}</p>
            </div>
            <p class="title">${escHtml(item.title || "Untitled registry entry")}</p>
            <span class="severity ${severityClass(score)}" title="CVSS score">${label}</span>
          </article>
        `;
      })
      .join("");
  })
  .catch(() => {
    summaryEl.textContent = "The HTML shell is available. The JSON feed could not be loaded in this context.";
  });
