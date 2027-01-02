"""Tests for scripts/generate_certificates.py. Run from blt-hackathons/, no network."""

import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import generate_certificates as gc
except ImportError:  # Pillow is only needed to make certificates
    gc = None

AFTER = datetime(2027, 4, 16, tzinfo=timezone.utc)


def event(*rows):
    return {"name": "BLT Top 50 · Season 1", "startTime": "2027-01-01T00:00:00Z", "endTime": "2027-03-31T23:59:59Z",
            "stats": {"season": {"size": 2, "finalAt": "2027-04-15T12:00:00Z", "standings": list(rows),
                                 "maintainers": [{"username": "boss", "points": 99}]}}}


def row(rank, name, points=10, **extra):
    return {"rank": rank, "username": name, "points": points, "merged": 1, **extra}


@unittest.skipUnless(gc, "Pillow is not installed")
class Certificates(unittest.TestCase):
    def test_only_people_on_the_final_list_get_one(self):
        data = event(row(1, "a"), row(2, "b", 0), row(3, "c"))
        self.assertEqual([r["username"] for r in gc.recipients(data, AFTER)], ["a"])

    def test_refuses_before_the_list_is_final_or_while_points_are_pending(self):
        with self.assertRaises(ValueError):
            gc.recipients(event(row(1, "a")), datetime(2027, 4, 15, 11, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            gc.recipients(event(row(1, "a", pendingMerged=1)), AFTER)

    def test_work_summary(self):
        self.assertEqual(gc.work_summary({"merged": 1, "smallMerged": 1, "reviews": 1, "issuesClosed": 3}),
                         "2 merged pull requests, 1 review and 3 closed issues")
        self.assertEqual(gc.work_summary({"reviews": 1}), "1 review")

    def test_file_names_cannot_leave_the_folder(self):
        self.assertEqual(gc.file_name("Some-One"), "some-one.jpg")
        for bad in ("../x", "a/b", "", ".hidden"):
            with self.assertRaises(ValueError):
                gc.file_name(bad)

    @unittest.skipUnless(Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf").exists(), "needs the DejaVu fonts")
    def test_renders_a_long_name(self):
        image = gc.render(row(1, "a"), "A Very Long Name That Would Not Fit " * 3, event())
        self.assertEqual(image.size, (1920, 1080))
        with tempfile.TemporaryDirectory() as folder:
            image.save(Path(folder) / "x.jpg")


if __name__ == "__main__":
    unittest.main()
