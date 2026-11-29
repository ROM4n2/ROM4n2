"""Contract tests for scripts/gen_assets.py (stdlib unittest)."""
import re
import sys
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gen_assets  # noqa: E402


class GenAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rendered = gen_assets.render_all()

    def test_story_asset_per_theme(self):
        self.assertEqual(sorted(self.rendered), ['story-dark.svg', 'story-light.svg'])

    def test_frameless_and_ids_unique(self):
        for name, svg in self.rendered.items():
            self.assertNotIn('clip-path', svg, name)
            ids = re.findall(r'\bid="([^"]+)"', svg)
            self.assertEqual(len(ids), len(set(ids)), name)

    def test_valid_xml_and_no_external_refs(self):
        for name, svg in self.rendered.items():
            xml.dom.minidom.parseString(svg)
            self.assertNotRegex(svg, r"https?://(?!www\.w3\.org)", name)
            self.assertNotIn("<script", svg, name)

    def test_deterministic(self):
        self.assertEqual(self.rendered, gen_assets.render_all())

    def test_no_emoji(self):
        emoji = re.compile("[\U0001F300-\U0001FAFF\u2702-\u27B0]")
        for name, svg in self.rendered.items():
            self.assertIsNone(emoji.search(svg), name)

    def test_tests_total_matches_data(self):
        import json
        data = json.loads(gen_assets.DATA.read_text(encoding="utf-8"))
        total = sum(r["count"] for r in data["tests"])
        self.assertEqual(f"{total:,}", data["tests_total_label"])

    def test_total_mismatch_is_rejected(self):
        import json
        data = json.loads(gen_assets.DATA.read_text(encoding="utf-8"))
        data["tests_total_label"] = "1"
        with self.assertRaises(ValueError):
            gen_assets.tests(data, gen_assets.THEMES["dark"])


if __name__ == "__main__":
    unittest.main()
