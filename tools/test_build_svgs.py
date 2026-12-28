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

    def test_readme_uses_every_asset_and_nothing_else(self):
        used = set(re.findall(r'(?:srcset|src)="([^"]+)"', README))
        self.assertEqual(used, {f"assets/{p.name}" for p in (build.ROOT / "assets").iterdir()})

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
