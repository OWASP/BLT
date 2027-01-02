#!/usr/bin/env node
// Adds a sponsor to a hackathon in public/js/hackathons-config.js from a `sponsorship` issue,
// commits it to main, comments on the issue and closes it.
// Run by .forkmesh/blt-hackathons--process-sponsor.yml (ported from the GitHub workflow of the same name).
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { readEvent, comment, closeIssue, commitBack, run } from "../../../scripts/actions/forge.mjs";
import { requireApproval } from "./approval.mjs";
import source from "../config-source.cjs";

const PROJECT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const CONFIG = "public/js/hackathons-config.js";
const NO_RESPONSE = "_No response_";
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Value of a `**Label:** value` line of the issue body. */
export function extractField(body, label) {
  const escaped = escapeRe(label);
  const match = body.match(new RegExp(`\\*\\*${escaped}:\\*\\*\\s*(.+?)(?:\\r?\\n|$)`, "i"));
  return match ? match[1].trim() : "";
}

/** Returns {error, reason} or {config, hackathon, sponsorName, slug}. */
export function addSponsor(config, body) {
  const hackathonName = extractField(body, "Hackathon");
  const sponsorName = extractField(body, "Sponsor Name / Company");
  const website = extractField(body, "Website");
  const amount = extractField(body, "Sponsorship Amount");

  const missing = [];
  if (!hackathonName) missing.push("Hackathon");
  if (!sponsorName) missing.push("Sponsor Name / Company");
  if (!amount) missing.push("Sponsorship Amount");
  if (missing.length > 0) {
    return {
      error: `❌ Could not process sponsor request — the following required fields are missing:\n\n${missing.map((f) => `- **${f}**`).join("\n")}\n\nPlease edit the issue to include all required fields.`,
      reason: "Missing required fields: " + missing.join(", "),
    };
  }

  if (website && website !== NO_RESPONSE && !/^https?:\/\/[^\s"'<>]+$/i.test(website)) {
    return { error: "❌ **Website** must be an `https://` address.", reason: "Invalid website" };
  }

  let HACKATHONS_CONFIG;
  try {
    HACKATHONS_CONFIG = source.parseConfig(config);
  } catch (e) {
    return { error: `❌ Failed to parse \`${CONFIG}\`: ${e.message}`, reason: "Config parse error: " + e.message };
  }

  const wanted = hackathonName.toLowerCase().trim();
  let hackathon = HACKATHONS_CONFIG.hackathons.find((h) => h.name.toLowerCase().trim() === wanted);
  if (!hackathon) {
    hackathon = HACKATHONS_CONFIG.hackathons.find(
      (h) => h.name.toLowerCase().includes(hackathonName.toLowerCase()) ||
        hackathonName.toLowerCase().includes(h.name.toLowerCase()),
    );
  }
  if (!hackathon) {
    const available = HACKATHONS_CONFIG.hackathons.map((h) => `\`${h.name}\``).join(", ");
    return {
      error: `❌ No hackathon found matching **"${hackathonName}"**.\n\nAvailable hackathons: ${available}\n\nPlease edit the issue with the exact hackathon name.`,
      reason: "Hackathon not found: " + hackathonName,
    };
  }

  const slug = hackathon.slug;
  const newSponsor = {
    name: sponsorName,
    website: website && website !== NO_RESPONSE ? website : "",
    amount,
    level: "partner",
    logo: "",
  };
  const newSponsorJSON = JSON.stringify(newSponsor);

  // Quotes are escaped inside the config's string literals, so this only matches the slug property.
  const slugAt = source.findCode(config, new RegExp(`slug:\\s*${escapeRe(JSON.stringify(slug))}`));
  if (!slugAt) {
    return { error: `❌ Could not locate slug \`${slug}\` in \`${CONFIG}\`.`, reason: "Could not locate slug in config: " + slug };
  }
  const notUpdated = {
    error: `❌ Could not update the sponsors array in the config for hackathon **"${hackathon.name}"**. Please update \`${CONFIG}\` manually.`,
    reason: "Sponsors array not found in hackathon block",
  };
  const open = source.findCode(config, /sponsors:\s*\[/, slugAt.end);
  const close = open ? source.closingBracket(config, open.end) : -1;
  if (close === -1) return notUpdated;
  const inner = config.slice(open.end, close).trimEnd();
  const separator = !hackathon.sponsors?.length || inner.endsWith(",") ? "" : ",";
  const updated = `${config.slice(0, open.end)}${inner}${separator}\n                ${newSponsorJSON}\n            ${config.slice(close)}`;

  (hackathon.sponsors ||= []).push(newSponsor);
  if (!source.matchesConfig(updated, HACKATHONS_CONFIG)) return notUpdated;
  return { config: updated, hackathon, sponsorName, slug };
}

async function main() {
  const event = readEvent();
  const issue = event.issue;
  if (!issue) throw new Error("no issue in the event payload");
  if (!(await requireApproval(event))) return;
  const n = issue.number;
  const configPath = join(PROJECT, CONFIG);

  const result = addSponsor(readFileSync(configPath, "utf8"), issue.body || "");
  if (result.error) {
    await comment(n, result.error);
    console.error(result.reason);
    process.exit(1);
  }
  writeFileSync(configPath, result.config, "utf8");
  console.log(`Sponsor "${result.sponsorName}" added to hackathon "${result.hackathon.name}" (${result.slug}).`);

  commitBack({
    cwd: PROJECT,
    message: `blt-hackathons: add sponsor ${result.sponsorName} to ${result.slug} (issue #${n})`,
    paths: [CONFIG],
    deploy: "blt-hackathons",
  });

  await comment(n, `✅ **${result.sponsorName}** has been added as a sponsor for **${result.hackathon.name}**!\n\nThey will appear in the Sponsors section after the next deployment.\n\n> 💡 Payment should be arranged directly through [GitHub Sponsors](https://github.com/sponsors).`);
  await closeIssue(n);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) run(main);
