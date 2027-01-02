"""public/index.html escapes registry entries before inserting them as HTML."""

import pathlib
import re
import shutil
import subprocess
import unittest

PUBLIC = pathlib.Path(__file__).resolve().parents[1] / "public"
PAGE = PUBLIC / "index.html"
ENTRIES = PUBLIC / "assets" / "entries.js"

# Runs entries.js on a feed whose every field is markup, and prints the HTML it builds.
RENDER = """
const fs = require("fs");
const bad = "<img src=x onerror=alert(1)>";
const nodes = { "#entries": {}, "#entry-summary": {} };
globalThis.document = { querySelector: (s) => nodes[s] };
globalThis.window = { location: { origin: "https://cve.example" } };
const item = { id: bad, url: "/cves/" + bad, title: bad, published: bad, severity: bad };
globalThis.fetch = async () => ({ ok: true, json: async () => ({ items: [item], updated: bad }) });
(0, eval)(fs.readFileSync(process.argv[1], "utf8"));
setTimeout(() => console.log(nodes["#entries"].innerHTML), 20);
"""


class IndexPageTest(unittest.TestCase):
    def test_page_has_no_inline_script(self):
        page = PAGE.read_text()
        self.assertEqual(re.findall(r"<script(?![^>]*\bsrc=)", page), [])
        self.assertIsNone(re.search(r"<[^>]+\son\w+=", page))

    def test_csp_blocks_inline_script(self):
        headers = (PUBLIC / "_headers").read_text()
        script_src = re.search(r"script-src ([^;]*)", headers).group(1)
        self.assertNotIn("unsafe-inline", script_src)
        self.assertIn("script-src-attr 'none'", headers)

    @unittest.skipIf(shutil.which("node") is None, "node not installed")
    def test_feed_fields_are_never_parsed_as_html(self):
        result = subprocess.run(["node", "-e", RENDER, str(ENTRIES)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Unpublished", result.stdout)
        self.assertNotIn("<img", result.stdout)


if __name__ == "__main__":
    unittest.main()
