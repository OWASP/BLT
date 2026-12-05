"""Frontend regression tests for blt-dash/public/index.html (Issue #171).

Verifies acceptance criteria:
  1. Title is static: <title> tag exists and document.title is never dynamically overwritten.
  2. Tiles don't look clickable: .tile and its sub-selectors do not specify cursor: pointer.
  3. Reduced motion: prefers-reduced-motion media query is respected in CSS and JS.
  4. Visible clock element exists and receives the dynamic UTC timestamp.
"""

import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
INDEX_HTML = PROJECT / 'public' / 'index.html'


class TestFrontendRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not INDEX_HTML.is_file():
            raise FileNotFoundError(f"Missing {INDEX_HTML}")
        cls.content = INDEX_HTML.read_text(encoding='utf-8')

    def test_title_is_static(self):
        """<title> exists and document.title is never dynamically rewritten in script."""
        self.assertRegex(
            self.content,
            r'<title>\s*Cyber Security Dashboard - BLT-Dash\s*</title>',
            "Expected static <title>Cyber Security Dashboard - BLT-Dash</title>"
        )
        self.assertNotIn(
            'document.title =',
            self.content,
            "document.title should not be dynamically rewritten; title must remain static."
        )

    def test_visible_clock_element_exists_and_updated(self):
        """Page has a visible #clock element and updateTime() writes to its textContent."""
        self.assertIn('id="clock"', self.content)
        # Verify script writes to the visible clock element
        self.assertRegex(
            self.content,
            r'clockEl\.textContent\s*=\s*ts;',
            "updateTime() must write timestamp to clockEl.textContent."
        )

    def test_tiles_not_clickable(self):
        """Neither .tile nor any of its sub-selectors must set cursor: pointer."""
        # Find all style blocks
        style_matches = re.findall(r'<style>(.*?)</style>', self.content, re.DOTALL)
        self.assertTrue(style_matches, "Expected <style> block in index.html")
        styles = " ".join(style_matches)

        # Find any CSS rules targeting .tile
        tile_rules = re.findall(r'(\.tile[^{]*)\{([^}]+)\}', styles)
        self.assertTrue(tile_rules, "Expected CSS rules for .tile")
        for selector, rule in tile_rules:
            self.assertNotIn(
                'cursor: pointer',
                rule,
                f"Selector '{selector.strip()}' must not use cursor: pointer"
            )

    def test_reduced_motion_css_present(self):
        """CSS includes @media (prefers-reduced-motion: reduce) rule disabling animations and smooth scrolling."""
        self.assertIn('@media (prefers-reduced-motion: reduce)', self.content)
        match = re.search(
            r'@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{(.*?)\n\s*\}',
            self.content,
            re.DOTALL
        )
        self.assertIsNotNone(match, "Could not find reduced-motion CSS block")
        block_text = match.group(1)
        self.assertIn('animation: none', block_text)
        self.assertIn('transition: none', block_text)
        self.assertIn('scroll-behavior: auto', block_text)

    def test_reduced_motion_script_handling(self):
        """Script queries prefers-reduced-motion and skips the interval when matched."""
        self.assertIn('prefers-reduced-motion: reduce', self.content)
        # Ensures old buggy ternary (running every 2000ms) was removed:
        self.assertNotIn(
            'setInterval(animateTiles, reduceMotion ? 2000 : 400)',
            self.content,
            "Tile animation should not run every 2000ms under reduced motion; it must be skipped."
        )
        # Verifies SVG animations are paused and can be unpaused:
        self.assertIn('pauseAnimations', self.content)
        self.assertIn('unpauseAnimations', self.content)
        # Verifies active flashes are cleared when motion is reduced:
        self.assertIn("classList.remove('flash')", self.content)
        # Verifies dynamic change listener is attached for live DevTools emulation:
        self.assertRegex(
            self.content,
            r"motionQuery\.addEventListener\(\s*['\"]change['\"]\s*,\s*syncMotion\s*\)",
            "motionQuery.addEventListener('change', syncMotion) must be registered."
        )
        # Verifies Safari < 14 addListener fallback:
        self.assertRegex(
            self.content,
            r"motionQuery\.addListener\(\s*syncMotion\s*\)",
            "motionQuery.addListener(syncMotion) fallback must be registered."
        )


if __name__ == '__main__':
    unittest.main()
