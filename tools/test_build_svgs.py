"""Run: uv run --with fonttools python -m unittest discover -s tools"""

import re
import unittest
from xml.etree import ElementTree

import build_svgs as build

README = (build.ROOT / "README.md").read_text()


class ProfileTest(unittest.TestCase):
    def test_assets_are_current_and_self_contained(self):
        for name, draw in build.DRAWINGS.items():
            for theme in build.THEMES:
                for compact in (False, True):
                    file = build.ROOT / "assets" / f"{name}-{theme}{'-compact' if compact else ''}.svg"
                    svg = draw(theme, compact).render()  # also fails if any text leaves the drawing
                    with self.subTest(file.name):
                        self.assertEqual(file.read_text(), svg, "run tools/build_svgs.py")
                        ElementTree.fromstring(svg)
                        self.assertNotRegex(svg, r"<script|<foreignObject|<text|@import|url\((?!#)|href=\"(?!#)")

    def test_readme_uses_only_intended_assets(self):
        used = set(re.findall(r'(?:srcset|src)="([^"]+)"', README))
        # The README shows these side by side, so it uses their compact drawings at every width.
        unused = {f"assets/{name}-{theme}.svg" for name in build.PAIRED for theme in build.THEMES}
        # Always show the horizontal intro, even in narrow or embedded browsers.
        unused.update(f"assets/hero-{theme}-compact.svg" for theme in build.THEMES)
        files = {f"assets/{p.name}" for p in (build.ROOT / "assets").iterdir()}
        self.assertEqual(used - files, set(), "README points at missing assets")
        self.assertEqual(files - used, unused)

    def test_paired_cards_share_one_size(self):
        for name in build.PAIRED:
            for theme in build.THEMES:
                self.assertIn('width="360" height="552" viewBox="0 0 360 552"', build.DRAWINGS[name](theme, True).render(), name)

    def test_nothing_private_or_retired_is_published(self):
        everything = README + "".join(p.read_text() for p in (build.ROOT / "tools").glob("build_*.py"))
        self.assertNotRegex(everything, r"(?i)\b\d{1,3}(\.\d{1,3}){3}\b|[\w.]+@[\w-]+\.\w+|longhi|after ?life|archive.?zero|ollama")

    def test_motion_is_optional(self):
        style = build.hero("dark", False).style
        resting, moving = style.split("@media (prefers-reduced-motion:no-preference)")
        self.assertNotIn("animation", resting)
        self.assertIn("animation", moving)


if __name__ == "__main__":
    unittest.main()
