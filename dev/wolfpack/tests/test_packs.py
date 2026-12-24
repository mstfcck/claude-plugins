"""Discipline packs: one per profile discipline, an INDEX that routes to ref/ sections."""
import re
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
PLUGIN = REPO / "plugins" / "wolfpack"
PACKS = PLUGIN / "skills" / "wolfpack" / "packs"
PROFILE = PLUGIN / "templates" / "profile.md"

HEADINGS = ["## When it applies", "## Light: self-check while building", "## Full", "## Sections (`ref/`)"]
MAX_INDEX_LINES = 60
MAX_REF_LINES = 150
# Packs are read by path: plugin variables are not substituted there.
STALE = re.compile(r"\$\{CLAUDE_")


def disciplines():
    rows = re.findall(r"^\| ([a-z-]+) \| (?:none|light|full) \|", PROFILE.read_text(encoding="utf-8"), re.M)
    return rows


class PackTest(unittest.TestCase):
    def test_every_profile_discipline_has_a_pack(self):
        names = disciplines()
        self.assertEqual(len(names), 16)
        for name in names:
            self.assertTrue((PACKS / name / "INDEX.md").is_file(), name)
        extra = {p.name for p in PACKS.iterdir() if p.is_dir() and not p.name.startswith(".")} - set(names)
        self.assertEqual(extra, set())

    def test_index_shape(self):
        for index in sorted(PACKS.glob("*/INDEX.md")):
            with self.subTest(pack=index.parent.name):
                text = index.read_text(encoding="utf-8")
                self.assertLessEqual(len(text.splitlines()), MAX_INDEX_LINES)
                self.assertTrue(text.startswith("# "), "title first")
                self.assertRegex(text, r"(?m)^Standard: .+")
                positions = [text.find(h) for h in HEADINGS]
                self.assertNotIn(-1, positions, f"missing one of {HEADINGS}")
                self.assertEqual(positions, sorted(positions), "headings out of order")
                light = text[positions[1]:positions[2]]
                items = re.findall(r"(?m)^\d+\. ", light)
                self.assertTrue(1 <= len(items) <= 5, f"light checklist has {len(items)} items")
                self.assertIsNone(STALE.search(text), STALE.search(text) and STALE.search(text).group(0))

    def test_sections_table_matches_ref_files(self):
        for index in sorted(PACKS.glob("*/INDEX.md")):
            with self.subTest(pack=index.parent.name):
                text = index.read_text(encoding="utf-8")
                section = text[text.find(HEADINGS[3]):]
                named = re.findall(r"(?m)^\| `([^`]+\.md)` \|", section)
                ref = index.parent / "ref"
                present = sorted(p.name for p in ref.glob("*.md")) if ref.is_dir() else []
                self.assertEqual(sorted(named), present)

    def test_ref_files(self):
        for ref in sorted(PACKS.glob("*/ref/*.md")):
            with self.subTest(ref=f"{ref.parent.parent.name}/{ref.name}"):
                text = ref.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("# "))
                self.assertLessEqual(len(text.splitlines()), MAX_REF_LINES)
                self.assertIsNone(STALE.search(text), STALE.search(text) and STALE.search(text).group(0))


if __name__ == "__main__":
    unittest.main()
