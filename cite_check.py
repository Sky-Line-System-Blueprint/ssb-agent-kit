# Bản chép nguyên văn SSB scripts/cite_check.py @ dcbc1dc4 (ADR-105 §2: một hàm kiểm cho mọi luồng) — sửa ở SSB rồi chép lại, không sửa tại đây.
"""Kiểm căn cứ dùng chung (ADR-105 §2): mã có thật + trích nguyên văn.

Một hàm cho mọi luồng có AI — bộ P (``p_engine.coverage``), độ bám nguồn F3 ở f3_builder (xuất qua
``tools/f3b_core_export.py``), lệnh kiểm câu trả lời của kit. Chỉ dùng thư viện chuẩn để chép sang repo khác được.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

_WS = re.compile(r"\s+")
_PUNCT = re.compile(r"[^\w\s]", re.U)
# Chỉ dấu lược rỗng chữ; chữ trong ngoặc vuông là chữ của câu trích, phải có nguyên văn (#937)
_ELLIPSIS = re.compile(r"\[\s*(?:…|\.\.\.)\s*\]|…|\.\.\.")
STEP_REF = re.compile(r"^(.+)\|([^|]+)$")  # ``QT_…|B3`` — mã F3 kèm bước


def fold(text: str) -> str:
    """Gập dấu + Đ→D + chữ hoa — so mã (``QT_ĐHCM_01`` ≡ ``QT_DHCM_01``)."""
    s = str(text or "").replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch)).upper().strip()


def _quote_key(text: str) -> str:
    return _WS.sub(" ", _PUNCT.sub(" ", fold(text))).strip()


def quote_in(quote: str, text: str) -> bool:
    """Đoạn trích có nguyên văn trong ``text`` không — so sau khi gập dấu, bỏ dấu câu, thu khoảng trắng (chữ OCR xuống
    dòng giữa câu). Trích có lược (``…``, ``...``, ``[…]``, ``[...]``) thì từng đoạn phải có, đúng thứ tự; đoạn dưới
    3 chữ bỏ qua. Chữ trong ngoặc vuông so như mọi chữ khác: ``[sửa đổi]``, ``[1]`` do người trích thêm thì trượt."""
    hay = _quote_key(text)
    parts = [k for p in _ELLIPSIS.split(str(quote or "")) if len((k := _quote_key(p)).split()) >= 3]
    if not parts or not hay:
        return False
    at = 0
    for k in parts:
        at = hay.find(k, at)
        if at < 0:
            return False
        at += len(k)
    return True


def cite_problem(c: dict[str, Any], *, known: dict[str, set[str]], steps: dict[str, list[str]] | None,
                 doc_text: dict[str, str], restricted: set[str]) -> str | None:
    """Một căn cứ ``{loai, ma, trich}`` đứng được không (K7o): ``None`` là đạt, chuỗi là lý do không đạt.

    ``known`` = ``{loai: tập mã có trong gói}`` (F2, DOC, và BM / VT ở gói đề). F3 ghi ``QT_…`` hoặc ``QT_…|B3`` —
    F3 phải có, bước phải có khi ``steps`` có. DOC hạn chế không được làm căn cứ có trích. DOC có chữ thì ``trich``
    phải nằm nguyên văn trong toàn văn (``quote_in``); DOC không có chữ chỉ đứng được bằng tên — không đạt."""
    kind, code, quote = str(c.get("loai") or ""), str(c.get("ma") or "").strip(), str(c.get("trich") or "")
    if kind == "F3":
        m = STEP_REF.match(code)
        f3, step = (m.group(1), m.group(2)) if m else (code, None)
        if f3 not in (known.get("F3") or set()):
            return f"F3 «{f3}» không có"
        if step and steps is not None and step not in steps.get(f3, []):
            return f"bước «{code}» không có"
        return None
    if code not in (known.get(kind) or set()):
        return f"{kind} «{code}» không có trong gói"
    if kind != "DOC":
        return None
    if code in restricted:
        return f"DOC {code} hạn chế — không làm căn cứ có trích"
    text = doc_text.get(code)
    if text is None:
        return f"DOC {code} chưa có chữ — căn cứ chỉ là tên văn bản"
    if not quote_in(quote, text):
        return f"trích của DOC {code} không thấy nguyên văn trong văn bản"
    return None
