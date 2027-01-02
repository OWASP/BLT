"""Accessibility and filter-state tests for blt-ideas/scripts/generate_page.py."""

import re
import sys
import unittest
from pathlib import Path

BLT_IDEAS_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BLT_IDEAS_ROOT / "scripts"))

import generate_page  # noqa: E402


class TestTableAccessibilityAndNoResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        idea_files = sorted(
            BLT_IDEAS_ROOT.glob("Idea-*.md"),
            key=lambda p: generate_page.sort_key(p.stem.replace("Idea-", "")),
        )
        ideas = [generate_page.parse_idea_file(p) for p in idea_files]
        overlap_matrix = generate_page.build_overlap_matrix(ideas)
        cls.html = generate_page.generate_html(ideas, overlap_matrix)

    def test_table_headers_use_buttons_and_aria_sort(self):
        headers = re.findall(
            r'<th data-col="(\d+)"([^>]*)>(.*?)</th>',
            self.html,
            re.DOTALL,
        )
        self.assertEqual(len(headers), 8)
        for col, attrs, inner in headers:
            self.assertIn('aria-sort="none"', attrs, f"Missing aria-sort on col {col}")
            self.assertRegex(
                inner.strip(),
                r'^<button type="button">.+</button>$',
                f"Header col {col} should wrap label in <button type=\"button\">",
            )

    def test_no_results_element_and_live_region(self):
        match = re.search(r'<p id="no-results"([^>]*)>.*?</p>', self.html, re.DOTALL)
        self.assertIsNotNone(match, "Expected #no-results element")
        attrs = match.group(1)
        self.assertIn('aria-live="polite"', attrs)
        self.assertIn("hidden", attrs)

    def test_sort_and_filter_scripts_update_aria_sort_and_no_results(self):
        self.assertIn("thead th[data-col] button", self.html)
        self.assertIn("th.setAttribute('aria-sort', sortDir === 1 ? 'ascending' : 'descending')", self.html)
        self.assertIn("th.setAttribute('aria-sort', 'none')", self.html)
        self.assertIn("if (noResults) noResults.hidden = visible > 0;", self.html)


if __name__ == "__main__":
    unittest.main()
