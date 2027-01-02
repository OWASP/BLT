"""Unit tests for blt-ideas/scripts/generate_page.py."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generate_page  # noqa: E402


class TestParseIdeaFile(unittest.TestCase):
    def _write_idea(self, tmpdir: str, name: str, content: str) -> Path:
        path = Path(tmpdir) / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_title_cleanup_em_en_hyphen(self):
        cases = [
            ("Idea-A.md", "# Idea A — CVE Pipeline\n", "CVE Pipeline"),
            ("Idea-B.md", "# Idea B – Rewards System\n", "Rewards System"),
            ("Idea-C.md", "# Idea C - University Labs\n", "University Labs"),
            ("Idea-E.1.md", "# Idea E.1 — Security Triage\n", "Security Triage"),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for filename, content, expected in cases:
                path = self._write_idea(tmpdir, filename, content)
                parsed = generate_page.parse_idea_file(path)
                self.assertEqual(parsed["title"], expected)

    def test_oneliner_extraction_variants(self):
        variants = [
            ("Idea-A.md", "# Idea A\n**One line:** Bold colon inside\n", "Bold colon inside"),
            ("Idea-B.md", "# Idea B\n**One line**: Bold colon outside\n", "Bold colon outside"),
            ("Idea-C.md", "# Idea C\nOne line: Plain prefix\n", "Plain prefix"),
            ("Idea-D.md", "# Idea D\nNo summary here\n", ""),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for filename, content, expected in variants:
                path = self._write_idea(tmpdir, filename, content)
                parsed = generate_page.parse_idea_file(path)
                self.assertEqual(parsed["one_liner"], expected)

    def test_discussion_number_extraction(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with_disc = self._write_idea(
                tmpdir,
                "Idea-A.md",
                "# Idea A — Test\nDiscussion: https://github.com/orgs/OWASP-BLT/discussions/5703\n",
            )
            without_disc = self._write_idea(
                tmpdir,
                "Idea-B.md",
                "# Idea B — Test\nNo discussion link\n",
            )
            parsed_with = generate_page.parse_idea_file(with_disc)
            self.assertEqual(parsed_with["discussion_num"], "5703")
            self.assertEqual(
                parsed_with["discussion_url"],
                "https://github.com/orgs/OWASP-BLT/discussions/5703",
            )

            parsed_without = generate_page.parse_idea_file(without_disc)
            self.assertEqual(parsed_without["discussion_num"], "")
            self.assertEqual(parsed_without["discussion_url"], "")

    def test_related_ideas_and_repo_extraction(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = self._write_idea(
                tmpdir,
                "Idea-A.md",
                (
                    "# Idea A — Test\n"
                    "Repository: OWASP/BLT-CVE\n"
                    "Builds on Idea A and connects with Idea B and Idea E.1.\n"
                ),
            )
            parsed = generate_page.parse_idea_file(path)
            self.assertEqual(parsed["blt_repo"], "OWASP-BLT/BLT-CVE")
            self.assertEqual(parsed["related"], ["B", "E.1"])


class TestSortKeyAndOverlap(unittest.TestCase):
    def test_sort_key_ordering(self):
        ids = ["S", "L2", "E.2", "M-S", "E.1", "L", "M", "RS", "R"]
        ordered = sorted(ids, key=generate_page.sort_key)
        self.assertEqual(
            ordered,
            ["E.1", "E.2", "L", "L2", "M", "M-S", "R", "RS", "S"],
        )

    def test_build_overlap_matrix_is_symmetric(self):
        ideas = [
            {"id": "A", "related": ["B"]},
            {"id": "B", "related": []},
            {"id": "C", "related": []},
        ]
        matrix = generate_page.build_overlap_matrix(ideas)
        self.assertTrue(matrix["A"]["B"])
        self.assertTrue(matrix["B"]["A"])
        self.assertFalse(matrix["A"]["C"])
        self.assertFalse(matrix["C"]["A"])
        self.assertFalse(matrix["A"]["A"])


class TestRenderIdeaGroupLinks(unittest.TestCase):
    def test_unknown_id_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "Unknown curated idea ID: ZZZ"):
            generate_page.render_idea_group_links(["ZZZ"], {})


if __name__ == "__main__":
    unittest.main()
