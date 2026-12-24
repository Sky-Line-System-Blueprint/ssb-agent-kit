"""Kiểm skill tự khai frontmatter, metadata.run và các mục bắt buộc trong SKILL.md."""
from __future__ import annotations

import unittest
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[1] / ".claude" / "skills" / "ssb-lookup" / "SKILL.md"
RUN_MONG_DOI = "inline"
EXPECTED_NAME = "ssb-lookup"
RUN_VALUES = frozenset({"inline", "background", "own_session", "ticket"})
MACHINE_VALUES = frozenset({"any", "windows", "mac", "pc"})
HEADING_ORDER = (
    "Đầu vào cần hỏi",
    "Luật dẫn tới",
    "Các bước",
    "Chỗ dừng chờ người",
    "Đầu ra mẫu",
)
FORBIDDEN_CHARS = "\u00ad\u200b\u200c\u200d\ufeff"


def _load_skill(text: str) -> tuple[dict, str]:
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("SKILL.md thiếu frontmatter ---")
    meta = yaml.safe_load(parts[1])
    if not isinstance(meta, dict):
        raise TypeError("frontmatter phải là mapping YAML")
    return meta, parts[2]


def _headings(body: str) -> list[str]:
    return [ln[3:].strip() for ln in body.splitlines() if ln.startswith("## ")]


def _muc(body: str, title_prefix: str) -> str:
    start = body.index(f"## {title_prefix}")
    rest = body[start + 1 :]
    nxt = rest.find("\n## ")
    return body[start : start + 1 + nxt] if nxt >= 0 else body[start:]


class TuKhai(unittest.TestCase):
    def setUp(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        self.meta, self.body = _load_skill(text)

    def test_frontmatter_name_description(self) -> None:
        self.assertIsInstance(self.meta, dict)
        self.assertEqual(self.meta["name"], EXPECTED_NAME)
        self.assertIn("Dùng khi", self.meta["description"])

    def test_metadata_run(self) -> None:
        metadata = self.meta["metadata"]
        self.assertIsInstance(metadata, dict)
        run = metadata["run"]
        self.assertIn(run, RUN_VALUES)
        self.assertEqual(run, RUN_MONG_DOI)
        machine = metadata["machine"]
        self.assertIn(machine, MACHINE_VALUES)
        version = metadata["version"]
        self.assertIsNotNone(version)
        self.assertRegex(str(version), r"^\d+\.\d+\.\d+$")

    def test_thu_tu_muc(self) -> None:
        heads = _headings(self.body)
        pos: list[int] = []
        for prefix in HEADING_ORDER:
            pos.append(next(i for i, h in enumerate(heads) if h.startswith(prefix)))
        self.assertEqual(pos, sorted(pos))

    def test_luat_dan_toi(self) -> None:
        muc = _muc(self.body, "Luật dẫn tới")
        self.assertNotIn("legal.md", self.body)
        self.assertIn("`AGENTS.md` ở gốc workspace", muc)
        self.assertIn("Tầng 1", muc)
        self.assertIn("Tầng 2", muc)
        self.assertIn("ssb-lookup", muc)

    def test_khong_ky_tu_an(self) -> None:
        raw = SKILL.read_text(encoding="utf-8")
        for ch in FORBIDDEN_CHARS:
            self.assertNotIn(ch, raw, msg=f"ký tự ẩn U+{ord(ch):04X}")


if __name__ == "__main__":
    unittest.main()