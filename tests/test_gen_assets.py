"""Contract tests for scripts/gen_assets.py and verify_profile.py (stdlib unittest)."""
import json
import re
import sys
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gen_assets  # noqa: E402
import verify_profile  # noqa: E402


class GenAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rendered = gen_assets.render_all()

    def test_all_chapter_assets_per_theme(self):
        expected = [
            "hero-dark.svg",
            "hero-light.svg",
            "monograph-dark.svg",
            "monograph-light.svg",
            "trace-dark.svg",
            "trace-light.svg",
        ]
        self.assertEqual(sorted(self.rendered), expected)

    def test_sharp_0px_geometry_and_size(self):
        for name, svg in self.rendered.items():
            self.assertNotIn("clip-path", svg, name)
            self.assertNotIn("feGaussianBlur", svg, name)
            self.assertNotIn("<script", svg.lower(), name)
            self.assertNotRegex(svg, r"\br[xy]\s*=", name)
            self.assertLess(len(svg.encode("utf-8")), 300 * 1024, name)

    def test_globally_unique_ids_across_all_svgs(self):
        all_ids: list[str] = []
        for name, svg in self.rendered.items():
            ids = re.findall(r'\bid="([^"]+)"', svg)
            self.assertEqual(len(ids), len(set(ids)), name)
            all_ids.extend(ids)
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_valid_xml_no_external_urls_and_deterministic(self):
        emoji = re.compile("[\U0001F300-\U0001FAFF\u2700-\u27BF]")
        for name, svg in self.rendered.items():
            xml.dom.minidom.parseString(svg)
            self.assertNotRegex(svg, r"https?://(?!www\.w3\.org)", name)
            self.assertIsNone(emoji.search(svg), name)
            self.assertNotIn("blind-llm-eyes", svg, name)
        self.assertEqual(self.rendered, gen_assets.render_all())

    def test_tests_total_matches_data_and_rejects_mismatch(self):
        data = json.loads(gen_assets.DATA.read_text(encoding="utf-8"))
        total = gen_assets.validate_totals(data)
        self.assertEqual(f"{total:,}", data["tests_total_label"])
        bad = dict(data, tests_total_label="1")
        with self.assertRaises(ValueError):
            gen_assets.validate_totals(bad)

    def test_contributions_json_single_source_sync(self):
        contrib = json.loads(gen_assets.CONTRIBUTIONS.read_text(encoding="utf-8"))
        mono = self.rendered["monograph-dark.svg"]
        for pkg in contrib["own_projects"]["pypi_packages"]:
            self.assertIn(f"PYPI {pkg['version']}", mono)
        s = contrib["summary"]
        self.assertIn(f"{s['merged_upstream_prs_mrs']} UPSTREAM MERGED", self.rendered["hero-dark.svg"])
        self.assertIn(f"{s['merged_upstream_prs_mrs']} MERGED PR/MR", mono)
        self.assertIn(f"{s['accepted_issues']} ACCEPTED ISSUES", mono)
        self.assertIn(f"{s['code_reviews']} ADK-GO REVIEWS", mono)
        self.assertIn(f"{s['open_upstream_prs_mrs']} IN REVIEW", mono)

    def test_build_preview_html_self_contained(self):
        html = gen_assets.build_preview_html(self.rendered)
        self.assertNotIn("<img ", html)
        self.assertNotIn(":root", html)
        self.assertEqual(len(re.findall(r'<svg class="plate-svg"', html)), 6)
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))

    def test_verify_profile_api_fallbacks(self):
        cases = [
            ("https://github.com/golang/go/issues/83044", "https://api.github.com/repos/golang/go/issues/83044"),
            ("https://github.com/modernc-org/sqlite/pull/20", "https://api.github.com/repos/modernc-org/sqlite/pulls/20"),
            ("https://gitlab.com/cznic/libc/-/merge_requests/46", "https://gitlab.com/api/v4/projects/cznic%2Flibc/merge_requests/46"),
            ("https://gitlab.com/beianderen", "https://gitlab.com/api/v4/users?username=beianderen"),
        ]
        for html_url, expected_api in cases:
            self.assertEqual(verify_profile.github_api_equivalent(html_url), expected_api)


if __name__ == "__main__":
    unittest.main()
