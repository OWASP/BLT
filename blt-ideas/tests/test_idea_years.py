"""Year-suffixed idea IDs: parsing, ordering, file names and the generated page."""

import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_page as gp  # noqa: E402


class IdeaYearTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, text=""):
        path = self.dir / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_split_id(self):
        for idea_id, expected in {
            "A-26": ("A", "26"), "E.1-26": ("E.1", "26"), "L2-26": ("L2", "26"),
            "M-S-26": ("M-S", "26"), "RS-27": ("RS", "27"), "A": ("A", ""), "M-S": ("M-S", ""),
        }.items():
            self.assertEqual(gp.split_id(idea_id), expected)

    def test_title_drops_the_whole_id(self):
        for idea_id in ("A-27", "M-S-26", "E.1-26"):
            for dash in "—–-":
                idea = gp.parse_idea_file(self.write(f"Idea-{idea_id}.md", f"# Idea {idea_id} {dash} Title\n"))
                self.assertEqual(idea["title"], "Title")

    def test_related_ideas_keep_their_year(self):
        idea = gp.parse_idea_file(
            self.write("Idea-A-27.md", "# Idea A-27 — X\nIdea A-26, Idea M-S-26, Idea B and Idea A.\n")
        )
        self.assertEqual(idea["related"], ["A-26", "B-27", "M-S-26"])

    def test_curated_repo_map_is_only_for_its_year(self):
        self.assertTrue(gp.parse_idea_file(self.write("Idea-A-26.md"))["blt_repo"].endswith("BLT-CVE"))
        self.assertFalse(gp.parse_idea_file(self.write("Idea-A-27.md"))["blt_repo"].endswith("BLT-CVE"))

    def test_newest_year_sorts_first(self):
        ids = ["B-26", "A-26", "M-S-26", "M-26", "N-26", "B-27", "A-27"]
        self.assertEqual(
            sorted(ids, key=gp.sort_key), ["A-27", "B-27", "A-26", "B-26", "M-26", "M-S-26", "N-26"]
        )

    def test_misnamed_files_stop_the_build(self):
        self.write("Idea-A-27.md")
        self.assertEqual(len(gp.find_idea_files(self.dir)), 1)
        for name in ("Idea-FC.md", "2027/Idea-FC.md", "2027/Idea-B-27.md"):
            path = self.write(name)
            with self.assertRaisesRegex(ValueError, re.escape(name)):
                gp.find_idea_files(self.dir)
            path.unlink()


class ContributorTests(unittest.TestCase):
    def test_bots_are_left_out(self):
        log = "\n".join([
            "noreply@anthropic.com|||Claude Opus 5.5",
            "1+copilot-swe-agent[bot]@users.noreply.github.com|||copilot-swe-agent[bot]",
            "ana@example.org|||Ana Abbot",
        ])
        with mock.patch.object(gp.subprocess, "run", return_value=mock.Mock(stdout=log)):
            self.assertEqual(gp.get_file_contributors("Idea-A-26.md"), ["Ana Abbot"])


class RepositoryIdeasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ideas = [gp.parse_idea_file(p) for p in gp.find_idea_files(ROOT)]

    def page(self, ideas):
        return gp.generate_html(ideas, gp.build_overlap_matrix(ideas))

    def test_every_reference_resolves(self):
        ids = {idea["id"] for idea in self.ideas}
        for idea in self.ideas:
            self.assertLessEqual(set(idea["related"]), ids, idea["filename"])

    def test_headings_match_file_names(self):
        for idea in self.ideas:
            match = re.match(rf"Idea ({gp.IDEA_ID_RE.pattern})", idea["raw_title"])
            if match:
                self.assertEqual(match.group(1), idea["id"])

    def test_details_links_exist(self):
        for name in re.findall(r"\]\((Idea-[^)]+)\)", (ROOT / "DETAILS.md").read_text(encoding="utf-8")):
            self.assertTrue((ROOT / name).is_file(), name)

    def test_same_letter_in_two_years_stays_apart(self):
        new = {**self.ideas[0], "id": "A-27", "year": "27", "filename": "Idea-A-27.md",
               "title": "New idea", "related": []}
        html = self.page([new] + [i for i in self.ideas if i["id"] != "A-27"])
        current = html.split('id="current-ideas"')[1].split("</section>")[0]
        self.assertIn("New idea", current)
        self.assertNotIn("-26.md", current)
        groups = html.split('id="project-groups"')[1].split("</section>")[0]
        self.assertIn("/Idea-A-26.md", groups)
        self.assertNotIn("/Idea-A-27.md", groups)

    def test_empty_current_year_says_so(self):
        html = self.page([i for i in self.ideas if i["year"] != gp.CURRENT_YEAR])
        self.assertIn(f"No 20{gp.CURRENT_YEAR} ideas have been added yet", html)


if __name__ == "__main__":
    unittest.main()
