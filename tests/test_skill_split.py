"""SKILL.md luôn nạp phải gọn; phần ít dùng ở references/ và không được mất luật hay tool nào (SSB#1178)."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / ".claude" / "skills" / "ssb-lookup"
SKILL = SKILL_DIR / "SKILL.md"
REFS = SKILL_DIR / "references"
MAX_BYTES = 10_000

# Chụp từ bản 0.1.0, trước khi tách. Thêm tool mới thì thêm vào đúng nhóm.
TOOLS_DAILY = (
    "resolve_role", "resolve_owner", "resolve_combo", "search_doc", "search_bm", "get_doc", "get_bm",
    "get_unit_des", "get_role_des", "get_system_status", "list_catalog", "submit_log",
)
TOOLS_BY_REF = {
    "organization.md": ("get_schema", "get_org_live", "get_org_tables", "get_functions"),
    "process.md": ("f3_role_duties", "f3_step_actors", "f3_role_impact", "f3_version", "list_deferred_issues"),
    "process_analysis.md": ("f3_flow", "f3_flow_steps", "f3_x_log", "f3_x_core", "f3_x_pair", "f3b_signals"),
    "process_set_p.md": ("p_sets", "p_get", "p_role", "p_report"),
    "skill_catalog.md": ("list_skills",),
    "task_ledger.md": (
        "task_list", "task_events", "task_files", "task_file_get", "task_pick", "task_create", "task_update",
        "task_status", "task_progress", "task_defect", "task_import", "task_file_add", "plan_create",
        "plan_update", "plan_close",
    ),
}
RULES_BY_FILE = {
    "SKILL.md": [1, 2, 3, 4, 5, 6, 7, 16, 17],
    "process.md": [8, 9, 10],
    "process_analysis.md": [11, 12, 14, 15],
    "process_set_p.md": [13],
}


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _rules(text: str) -> list[int]:
    body = text.split("## Quy tắc", 1)
    return [int(n) for n in re.findall(r"^(\d+)\. ", body[1], re.M)] if len(body) == 2 else []


def _pointer(name: str) -> str:
    """Dòng chỉ đường trong SKILL.md tới một file tham chiếu, ở mục Tool."""
    section = _read(SKILL).split("## Tool", 1)[1].split("\n## ", 1)[0]
    lines = [ln for ln in section.splitlines() if ln.startswith("- ") and f"`references/{name}`" in ln]
    return lines[0] if len(lines) == 1 else ""


class SkillSplit(unittest.TestCase):
    def test_skill_size(self):
        self.assertLess(len(_read(SKILL).encode("utf-8")), MAX_BYTES)

    def test_references_match_disk(self):
        named = set(re.findall(r"`references/([a-z_]+\.md)`", _read(SKILL)))
        self.assertEqual(named, {p.name for p in REFS.iterdir()})

    def test_every_rule_once(self):
        found = {p.name: _rules(_read(p)) for p in (SKILL, *REFS.glob("*.md"))}
        self.assertEqual({k: v for k, v in found.items() if v}, RULES_BY_FILE)

    def test_daily_tools_in_skill(self):
        text = _read(SKILL)
        for tool in TOOLS_DAILY:
            self.assertRegex(text, rf"`{tool}\b")

    def test_grouped_tools_have_pointer_and_detail(self):
        for name, tools in TOOLS_BY_REF.items():
            pointer, detail = _pointer(name), _read(REFS / name)
            self.assertTrue(pointer, f"SKILL.md phải có đúng một dòng chỉ đường tới {name}")
            for tool in tools:
                family = tool.split("_", 1)[0] + "_*"
                self.assertTrue(f"`{tool}`" in pointer or f"`{family}`" in pointer, f"{tool} thiếu ở dòng chỉ đường")
                self.assertRegex(detail, rf"`{tool}\b", f"{tool} thiếu trong {name}")

    def test_two_step_write_stays_in_skill(self):
        rule = _read(SKILL).split("\n17. ", 1)[1].split("\n## ", 1)[0]
        for part in ("không kèm `ma`", "chưa ghi", "`canh_bao`", "«Ghi không?»", "đồng ý rõ ràng",
                     "cùng tham số", "`base`"):
            self.assertIn(part, rule)

    def test_unit_not_found_needs_second_lookup(self):
        """`no_match` của `resolve_owner` chưa phải là không có đơn vị (#26)."""
        rule = _read(SKILL).split("\n## Quy tắc", 1)[1].split("\n1. ", 1)[1].split("\n2. ", 1)[0]
        line = next(ln for ln in rule.splitlines() if "`resolve_owner`" in ln)
        detail = _read(REFS / "organization.md").split("## Tra đơn vị theo tên", 1)[1].split("\n## ", 1)[0]
        for text in (line, detail):
            for part in ("`resolved_dv`", "not_owner_level", "`unit.id`", "no_match", "`get_unit_des"):
                self.assertIn(part, text)
        self.assertIn("`references/organization.md`", line)

    def test_skill_catalog_on_older_server(self):
        text = _read(REFS / "skill_catalog.md")
        for part in ("`Unknown tool`", "`HTTP 404`", "không kết luận là không có skill"):
            self.assertIn(part, text)

    def test_no_hidden_characters(self):
        for p in REFS.glob("*.md"):
            self.assertIsNone(re.search("[\u00ad\u200b\u200c\u200d\ufeff]", _read(p)), p.name)


if __name__ == "__main__":
    unittest.main()
