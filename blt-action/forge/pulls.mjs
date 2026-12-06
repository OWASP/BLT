// The forge's pull requests as the claim bots see them (blt-action/forge/assign.mjs and stale.mjs).
//
// Pull requests are read anonymously from the forge's `forkmesh/pulls` ledger branch, one
// `.forkmesh/pulls/<n>/pull.md` each (front matter, then the description). A pull request links an
// issue the way the forge's Development panel reads it: a closing keyword ("Fixes #12",
// "closes: #12", "Resolves issue #12") in its title or description, outside code.
export const FORGE_URL = "https://git.owaspblt.org";
export const FORGE_REPO = "owasp-blt/BLT";
export const PULL_LEDGER = "forkmesh/pulls";
const BLOB_BATCH = 50;

// forkmesh app/public/dashboard/js/06-repo-content.js PULL_CLOSING_REFERENCE.
const CLOSING_REFERENCE = /\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+(?:issues?\s+)?\[?#([1-9]\d{0,8})\b/gi;

const toMs = (ts) => {
  const n = Number(ts || 0);
  return n > 1e12 ? n : n * 1000;
};
const sameName = (a, b) => String(a ?? "").trim().toLowerCase() === String(b ?? "").trim().toLowerCase();

/** The text outside fenced code blocks and inline code (developmentProse on the forge). */
export function prose(text) {
  const lines = [];
  let fence = "";
  for (const raw of String(text ?? "").split("\n")) {
    const line = raw.trim();
    const marker = line.startsWith("```") || line.startsWith("~~~");
    if (fence) {
      if (marker && line.startsWith(fence)) fence = "";
      continue;
    }
    if (marker) {
      fence = line.slice(0, 3);
      continue;
    }
    lines.push(raw.replace(/`+[^`]*`+/g, " "));
  }
  return lines.join("\n");
}

/** Issue numbers a pull request's text closes, in order of appearance. */
export function closingRefs(text) {
  const numbers = [];
  for (const match of prose(text).matchAll(CLOSING_REFERENCE)) {
    const n = Number(match[1]);
    if (!numbers.includes(n)) numbers.push(n);
  }
  return numbers;
}

/** pull.md split into its front matter values and the description after it. */
export function parsePullFile(text) {
  const lines = String(text ?? "").split("\n");
  if (!lines.length || lines[0].trim() !== "---") return { meta: {}, body: "" };
  const meta = {};
  for (let i = 1; i < lines.length; i++) {
    const line = lines[i];
    if (line.trim() === "---") return { meta, body: lines.slice(i + 1).join("\n") };
    const at = line.indexOf(":");
    if (at > 0) meta[line.slice(0, at).trim()] = line.slice(at + 1).trim();
  }
  return { meta: {}, body: "" };
}

export const parseFrontMatter = (text) => parsePullFile(text).meta;

function blobText(blob) {
  if (blob == null) return null;
  if (typeof blob === "string") return blob;
  const content = blob.content ?? blob.text ?? "";
  return blob.encoding === "base64" ? Buffer.from(content, "base64").toString("utf8") : content;
}

/**
 * Every pull request in the forge ledger as [{number, author, status, opened, merged, base, issues}]
 * (`merged` is the merge time in ms, 0 if not merged; `issues` the issue numbers it closes).
 * `getJson(url)` returns {status, data}. A 404 for the ledger means no pull requests yet; any other
 * failure throws.
 */
export async function readPulls(getJson, { url = FORGE_URL, repo = FORGE_REPO } = {}) {
  const api = `${url.replace(/\/+$/, "")}/api/repo/${repo}`;
  const get = async (op, params) => {
    const query = new URLSearchParams(params).toString();
    const { status, data } = await getJson(`${api}/${op}?${query}`);
    if (status === 404) return null;
    if (status >= 400 || !data || typeof data !== "object") throw new Error(`forge ${op} answered ${status}`);
    return data;
  };
  const tree = await get("tree", [["path", ".forkmesh/pulls"], ["ref", PULL_LEDGER]]);
  if (!tree) return [];
  const numbers = (tree.entries || []).filter((e) => e?.type === "tree" && /^\d+$/.test(String(e.name))).map((e) => String(e.name));
  const pulls = [];
  for (let i = 0; i < numbers.length; i += BLOB_BATCH) {
    const chunk = numbers.slice(i, i + BLOB_BATCH);
    const paths = chunk.map((n) => `.forkmesh/pulls/${n}/pull.md`);
    const data = await get("blobs", [...paths.map((p) => ["path", p]), ["ref", PULL_LEDGER]]);
    const blobs = data?.blobs || {};
    chunk.forEach((n, j) => {
      const { meta, body } = parsePullFile(blobText(blobs[paths[j]]));
      if (!meta.authorName) return;
      const status = String(meta.status || "open").toLowerCase();
      pulls.push({
        number: Number(n),
        author: meta.authorName,
        status,
        opened: toMs(Number(meta.ts) || Date.parse(meta.ts) || 0),
        merged: status === "merged" ? toMs(Number(meta.mergedAt) || 0) : 0,
        base: String(meta.base || ""),
        issues: closingRefs(`${meta.title || ""}\n${body}`),
      });
    });
  }
  return pulls;
}

export async function fetchJson(url) {
  const response = await fetch(url, { headers: { Accept: "application/json" } });
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  return { status: response.status, data };
}

/** Pull requests that say they close issue `number`. */
export const linkedPulls = (pulls, number) => (pulls || []).filter((p) => (p.issues || []).includes(Number(number)));

/** True when `name` has an open pull request that closes issue `number`. */
export const inReview = (pulls, number, name) =>
  linkedPulls(pulls, number).some((p) => p.status === "open" && sameName(p.author, name));

/** Open pull requests by someone other than `name` that say they close issue `number`. */
export const othersFixing = (pulls, number, name) =>
  linkedPulls(pulls, number).filter((p) => p.status === "open" && !sameName(p.author, name));

/** The newest merged pull request into main that closes issue `number`, or null. */
export function mergedFix(pulls, number) {
  const merged = linkedPulls(pulls, number).filter((p) => p.status === "merged" && (!p.base || p.base === "main"));
  return merged.sort((a, b) => b.merged - a.merged || b.number - a.number)[0] || null;
}
