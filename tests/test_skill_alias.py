"""Bố cục skill `ssb-lookup` + bí danh `ssb` (SSB ADR-118). Chạy: python -m unittest discover -s tests"""
from __future__ import annotations

import importlib
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SKILL = ROOT / ".claude" / "skills" / "ssb-lookup" / "SKILL.md"
ALIAS = ROOT / ".claude" / "skills" / "ssb" / "SKILL.md"
RULE = ROOT / ".cursor" / "rules" / "ssb_lookup.mdc"
RULE_ALIAS = ROOT / ".cursor" / "rules" / "ssb.mdc"


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _name(text: str) -> str | None:
    m = re.search(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return None
    for line in m.group(1).splitlines():
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    return None


class SkillLayout(unittest.TestCase):
    def test_no_root_skill(self):
        self.assertFalse((ROOT / "SKILL.md").exists(), "không tạo SKILL.md ở gốc repo")

    def test_main_skill(self):
        text = _read(SKILL)
        self.assertEqual(_name(text), "ssb-lookup")
        for head in ("## Cách gọi", "## Tool", "## Quy tắc"):
            self.assertIn(head, text)

    def test_alias_skill_points_to_main(self):
        text = _read(ALIAS)
        self.assertEqual(_name(text), "ssb")
        self.assertIn("ssb-lookup/SKILL.md", text)
        self.assertNotIn("## Tool", text, "bí danh không chép bảng tool")
        self.assertNotIn("## Quy tắc", text, "bí danh không chép quy tắc")

    def test_cursor_rules(self):
        self.assertIn("ssb-lookup/SKILL.md", _read(RULE))
        self.assertIn("ssb_lookup.mdc", _read(RULE_ALIAS))

    def test_readme(self):
        text = _read(ROOT / "README.md")
        self.assertIn("Sky-Line-System-Blueprint/ssb_lookup.git", text)
        self.assertIsNone(re.search(r"ssbm_[A-Za-z0-9]{8,}", text), "README không chứa token")


class CodeStillRuns(unittest.TestCase):
    def test_cli_help(self):
        r = subprocess.run([sys.executable, "ssb.py", "-h"], cwd=ROOT, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))

    def test_imports(self):
        for mod in ("ssb_mcp_bridge", "ssb_config", "ssb_cite"):
            importlib.import_module(mod)


if __name__ == "__main__":
    unittest.main()
