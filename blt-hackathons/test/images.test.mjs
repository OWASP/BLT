import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";

const pub = new URL("../public/", import.meta.url);
const source = readFileSync(new URL("js/hackathons-config.js", pub), "utf8");
const { hackathons } = new Function(`${source}\nreturn HACKATHONS_CONFIG;`)();

test("every hackathon has its own banner image", () => {
  const seen = new Map();
  for (const { slug, bannerImage } of hackathons) {
    assert.ok(bannerImage, `${slug} has no bannerImage`);
    assert.ok(existsSync(new URL(encodeURI(bannerImage), pub)), `${slug}: ${bannerImage} is missing`);
    assert.ok(!seen.has(bannerImage), `${slug} shares its image with ${seen.get(bannerImage)}`);
    seen.set(bannerImage, slug);
  }
});
