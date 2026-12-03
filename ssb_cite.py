"""Kiểm căn cứ trong câu trả lời của agent (SSB ADR-105 §2, bước 6): mã có thật + trích nguyên văn, tra qua REST.

Câu trả lời kết bằng một khối ```json — ``{"can_cu": [{"loai", "ma", "trich"}, …]}`` hoặc thẳng danh sách; file ``.json``
là chính khối đó. Đạt / không đạt do ``cite_check.cite_problem`` quyết (cùng hàm của SSB); kit chỉ dựng tập mã có thật
từ REST và kiểm thêm đoạn trích trên bản ghi đã tra cho loại không phải DOC. Con số % chưa hiệu chỉnh — chỉ để xem.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
from pathlib import Path
from typing import Any, Callable

import cite_check

KINDS = ("VT", "DV", "DOC", "BM", "F3", "F0", "F1", "F2")
SUFFIXES = (".md", ".txt", ".json")
NOTE = ("Chưa hiệu chỉnh — con số chỉ để xem, không dùng để chặn (ADR-105 §3). Đếm theo căn cứ: mã có thật, "
        "đoạn trích nằm nguyên văn trong bản ghi SSB. Khẳng định không kèm căn cứ thì lệnh không thấy — QA gán nhãn mẫu.")
DOC_NOTE = "kênh máy chưa trả chữ văn bản — căn cứ DOC chưa đạt được (chờ SSB ADR-084)"
_PATHS = {"VT": "/api/v1/roles/", "DV": "/api/v1/units/", "DOC": "/api/v1/docs/", "BM": "/api/v1/forms/",
          "F3": "/api/v1/f3/versions/"}
_FENCE = re.compile(r"```json[ \t]*\r?\n(.*?)```", re.S | re.I)


def extract_cites(text: str, *, whole_json: bool = False) -> list[dict[str, Any]] | None:
    """Khối căn cứ cuối cùng parse được; ``None`` = không có khối."""
    for raw in reversed([text] if whole_json else _FENCE.findall(text)):
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        if isinstance(data, dict):
            data = data.get("can_cu")
        if isinstance(data, list):
            return [c if isinstance(c, dict) else {} for c in data]
    return None


def _flat(obj: Any) -> str:
    if isinstance(obj, dict):
        return "\n".join(_flat(v) for v in obj.values())
    if isinstance(obj, list):
        return "\n".join(_flat(v) for v in obj)
    return "" if obj is None or isinstance(obj, bool) else str(obj)


class Source:
    """Bản ghi SSB theo (loại, mã), nhớ trong một lần chạy. ``None`` = không có (hoặc token không được xem)."""

    def __init__(self, get: Callable[[str], Any]):
        self._get = get
        self._cache: dict[tuple[str, str], Any] = {}
        self._functions: dict[str, Any] | None = None

    def record(self, kind: str, code: str) -> Any:
        if (kind, code) not in self._cache:
            self._cache[(kind, code)] = self._fetch(kind, code)
        return self._cache[(kind, code)]

    def _fetch(self, kind: str, code: str) -> Any:
        if kind in ("F0", "F1", "F2"):
            if self._functions is None:
                self._functions = self._get("/api/v1/functions") or {}
            return next((r for r in self._functions.get(kind.lower()) or [] if r.get("id") == code), None)
        try:
            return self._get(_PATHS[kind] + urllib.parse.quote(code, safe=""))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise


def check_one(c: dict[str, Any], src: Source) -> str | None:
    """``None`` = căn cứ đạt; chuỗi = lý do không đạt."""
    kind = str(c.get("loai") or "").strip().upper()
    code = str(c.get("ma") or "").strip()
    quote = str(c.get("trich") or "")
    if kind not in KINDS:
        return f"loại «{kind or '?'}» lệnh chưa kiểm (nhận {', '.join(KINDS)})"
    if not code:
        return "thiếu mã"
    m = cite_check.STEP_REF.match(code) if kind == "F3" else None
    base = m.group(1) if m else code
    rec = src.record(kind, base)
    if rec is None and kind == "VT" and "|" in base:  # vị trí VT###|CS# → vị trí mẫu VT###
        rec = src.record(kind, base.split("|", 1)[0])
    core = (rec.get("core") or {}) if kind == "F3" and isinstance(rec, dict) else {}
    steps = {base: [str(s.get("id")) for s in core.get("steps") or [] if isinstance(s, dict)]} if core else None
    problem = cite_check.cite_problem({"loai": kind, "ma": code, "trich": quote},
                                      known={kind: {base} if rec is not None else set()}, steps=steps,
                                      doc_text={}, restricted=set())
    if rec is None:
        return f"{kind} «{base}» không có trong SSB (hoặc token không được xem)"
    if problem is not None:
        return f"{problem} — {DOC_NOTE}" if kind == "DOC" and "chưa có chữ" in problem else problem
    if quote.strip() and kind != "DOC":
        part: Any = rec
        if kind == "F3":
            part = next((s for s in core.get("steps") or [] if isinstance(s, dict) and m and str(s.get("id")) == m.group(2)),
                        core)
        if not cite_check.quote_in(quote, _flat(part)):
            return f"trích không thấy nguyên văn trong {kind} {code}"
    return None


def answer_files(target: Path) -> list[Path]:
    if target.is_dir():
        return sorted(p for p in target.iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES)
    return [target]


def run(files: list[Path], get: Callable[[str], Any]) -> dict[str, Any]:
    src = Source(get)
    answers: list[dict[str, Any]] = []
    by_kind: dict[str, dict[str, int]] = {}
    n_all = ok_all = no_block = 0
    for p in files:
        cites = extract_cites(p.read_text(encoding="utf-8-sig"), whole_json=p.suffix.lower() == ".json")
        if cites is None:
            no_block += 1
            answers.append({"file": str(p), "loi": "không có khối căn cứ ```json"})
            continue
        bad = []
        for i, c in enumerate(cites, 1):
            why = check_one(c, src)
            k = by_kind.setdefault(str(c.get("loai") or "?").strip().upper() or "?", {"n": 0, "dat": 0})
            k["n"] += 1
            if why is None:
                k["dat"] += 1
            else:
                bad.append({"i": i, "loai": c.get("loai"), "ma": c.get("ma"), "ly_do": why})
        n, ok = len(cites), len(cites) - len(bad)
        n_all, ok_all = n_all + n, ok_all + ok
        answers.append({"file": str(p), "n": n, "dat": ok, "pct": _pct(ok, n), "khong_dat": bad})
    for k in by_kind.values():
        k["pct"] = _pct(k["dat"], k["n"])
    return {"calibrated": False, "note": NOTE,
            "tong": {"cau_tra_loi": len(files), "khong_co_khoi": no_block, "n": n_all, "dat": ok_all, "pct": _pct(ok_all, n_all)},
            "theo_loai": by_kind, "cau_tra_loi": answers}


def _pct(ok: int, n: int) -> float | None:
    return round(100.0 * ok / n, 1) if n else None
