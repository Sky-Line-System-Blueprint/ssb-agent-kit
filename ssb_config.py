"""Cấu hình chung cho cầu nối MCP và CLI REST: địa chỉ SSB + token kênh máy.

Thứ tự ưu tiên:
  host  : env SSB_URL  → dòng đầu (không phải #) của host.txt
  token : env SSB_MACHINE_TOKEN → ~/.ssb/machine_token.txt (dùng chung mọi repo trên máy)
          → machine_token.local.txt (cạnh ssb.py, git bỏ qua)
          → machine_token.txt (legacy — git theo dõi, repo public)
Token chỉ lấy đúng chuỗi ``ssbm_`` + 40 hex trong dòng (bỏ qua dấu #, nháy, chữ Bearer, khoảng trắng dính kèm).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent
DEFAULT_HOST = "https://ssb-gov.skylineschool.edu.vn"  # SSB trên VM từ 16/10 — chỉ trong mạng công ty
_TOKEN_RE = re.compile(r"ssbm_[0-9a-f]{40}")
TOKEN_FILE = "machine_token.local.txt"  # nơi dán token — .gitignore bỏ qua, repo public không lộ
LEGACY_TOKEN_FILE = "machine_token.txt"  # file mẫu git theo dõi; dán vào đây thì dễ commit nhầm
SHARED_DIR = Path.home() / ".ssb"  # của kit: chỉ `ssb.py setup` ghi; f3_builder, ssb_documentation… chỉ đọc
SHARED_TOKEN_NAME = "machine_token.txt"
SHARED_SOURCE = "~/.ssb/machine_token.txt"  # nhãn nguồn in ở `check` (không in đường dẫn thật của người dùng)


def shared_token_path() -> Path:
    return SHARED_DIR / SHARED_TOKEN_NAME  # đọc SHARED_DIR lúc gọi — test thay được


def _first_value(path: Path) -> str:
    try:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                return s
    except OSError:
        pass
    return ""


def host() -> str:
    return (os.environ.get("SSB_URL") or _first_value(KIT_ROOT / "host.txt") or DEFAULT_HOST).strip().rstrip("/")


def _token_raw() -> tuple[str, str]:
    """(chuỗi thô, nguồn) — nguồn là "env", tên file, hoặc "" khi chưa dán."""
    raw = (os.environ.get("SSB_MACHINE_TOKEN") or "").strip()
    if raw:
        return raw, "env"
    raw = _first_value(shared_token_path())
    if raw:
        return raw, SHARED_SOURCE
    for name in (TOKEN_FILE, LEGACY_TOKEN_FILE):
        raw = _first_value(KIT_ROOT / name)
        if raw:
            return raw, name
    return "", ""


def token() -> str:
    """Token kênh máy hoặc "" nếu chưa dán. Dòng có ký tự thừa vẫn nhận nếu chứa đúng một token hợp lệ."""
    raw = _token_raw()[0]
    m = _TOKEN_RE.search(raw)
    return m.group(0) if m else raw


def token_source() -> str:
    return _token_raw()[1]


def token_problem() -> str | None:
    """Mô tả lỗi token để in cho người dùng (None = ổn)."""
    t = token()
    if not t:
        return "chưa có token — chạy python ssb.py setup (dán token kênh máy một lần)"
    if not _TOKEN_RE.fullmatch(t):
        return f"token sai định dạng ({len(t)} ký tự) — phải là ssbm_ + 40 ký tự 0-9a-f, chép bằng nút Copy ở tab Kênh máy"
    return None


def save_shared_token(tok: str) -> Path:
    """Ghi token vào file chung (ghi đè). Lỗi không bao giờ chứa token."""
    if not _TOKEN_RE.fullmatch(tok):
        raise ValueError("token sai định dạng — phải là ssbm_ + 40 ký tự 0-9a-f")
    path = shared_token_path()
    SHARED_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_text(tok + "\n", encoding="utf-8")
    if os.name != "nt":  # Windows: thư mục người dùng vốn đã riêng
        os.chmod(path, 0o600)
    return path
