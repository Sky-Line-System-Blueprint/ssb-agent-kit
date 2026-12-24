"""Cấu hình chung cho cầu nối MCP và CLI REST: địa chỉ SSB + token kênh máy.

Thứ tự ưu tiên:
  host  : env SSB_URL  → dòng đầu (không phải #) của host.txt
  token : env SSB_MACHINE_TOKEN → ~/.ssb/machine_token.txt (dùng chung mọi repo trên máy)
          → machine_token.local.txt (cạnh ssb.py, git bỏ qua)
          → machine_token.txt (legacy — git theo dõi, repo public)
Token chỉ lấy đúng chuỗi ``ssbm_`` + 40 hex trong dòng (bỏ qua dấu #, nháy, chữ Bearer, khoảng trắng dính kèm).

Máy nào có ``~/.ssb/allowed_roots`` (mỗi dòng một thư mục) thì token, từ bất kỳ nguồn nào ở trên, chỉ dùng được khi
thư mục đang đứng nằm trong danh sách; không có tệp đó thì không giới hạn. ``_token_raw`` là chỗ duy nhất đọc token
và luôn kiểm trước khi đọc.
"""
from __future__ import annotations

import os
import re
import sys
import unicodedata
from pathlib import Path, PurePath

KIT_ROOT = Path(__file__).resolve().parent
DEFAULT_HOST = "https://ssb-gov.skylineschool.edu.vn"  # SSB trên VM từ 16/10 — chỉ trong mạng công ty
_TOKEN_RE = re.compile(r"ssbm_[0-9a-f]{40}")
TOKEN_FILE = "machine_token.local.txt"  # nơi dán token — .gitignore bỏ qua, repo public không lộ
LEGACY_TOKEN_FILE = "machine_token.txt"  # file mẫu git theo dõi; dán vào đây thì dễ commit nhầm
SHARED_DIR = Path.home() / ".ssb"  # của kit: chỉ `ssb.py setup` ghi; f3_builder, ssb_documentation… chỉ đọc
SHARED_TOKEN_NAME = "machine_token.txt"
SHARED_SOURCE = "~/.ssb/machine_token.txt"  # nhãn nguồn in ở `check` (không in đường dẫn thật của người dùng)
ALLOWED_ROOTS_NAME = "allowed_roots"
ALLOWED_ROOTS_SOURCE = "~/.ssb/allowed_roots"
EXIT_NOT_ALLOWED = 4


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


class TokenNotAllowed(SystemExit):
    """Thư mục đang đứng không được dùng token. Là ``SystemExit`` để ``except Exception`` ở nơi gọi không nuốt mất."""

    def __init__(self, reason: str):
        super().__init__(EXIT_NOT_ALLOWED)
        self.reason = reason


def _list_exists(path: Path) -> bool:
    try:
        os.lstat(path)  # lstat: liên kết hỏng vẫn tính là có danh sách
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def allowed_roots() -> list[Path] | None:
    """Danh sách thư mục được dùng token; ``None`` = máy không đặt danh sách. Tệp có mà không dùng được → ``ValueError``."""
    path = SHARED_DIR / ALLOWED_ROOTS_NAME
    try:
        # Notepad tự thêm đuôi: bỏ qua im lặng thì người dùng tưởng đã giới hạn
        if _list_exists(path.with_name(f"{ALLOWED_ROOTS_NAME}.txt")):
            raise ValueError(f"tệp phải tên là {ALLOWED_ROOTS_NAME}, không có đuôi .txt")
        if not _list_exists(path):
            return None
    except OSError as e:
        raise ValueError(f"không đọc được ({e.__class__.__name__})") from e
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError as e:
        raise ValueError("không phải văn bản UTF-8") from e
    except OSError as e:
        raise ValueError(f"không đọc được ({e.__class__.__name__})") from e
    roots: list[Path] = []
    for no, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        try:
            root = Path(s).expanduser()
            if "\0" in s or not root.is_absolute():
                raise ValueError
            roots.append(root.resolve())
        except (OSError, RuntimeError, ValueError) as e:
            raise ValueError(f"dòng {no} không phải đường dẫn tuyệt đối hợp lệ") from e
    if not roots:
        raise ValueError("không có thư mục nào (muốn bỏ giới hạn thì xóa tệp)")
    return roots


def is_under(path: PurePath, root: PurePath) -> bool:
    """``path`` là ``root`` hoặc nằm trong đó, so theo từng thành phần. Đường dẫn Windows không phân biệt hoa thường."""
    return path == root or root in path.parents


def _nfc(path: Path) -> Path:
    # macOS coi hai cách mã hóa dấu tiếng Việt là cùng một tên; hệ khác thì là hai thư mục
    return Path(unicodedata.normalize("NFC", str(path))) if sys.platform == "darwin" else path


def access_problem() -> str | None:
    """Lý do thư mục đang đứng không được dùng token (``None`` = được dùng). Không đọc token."""
    try:
        roots = allowed_roots()
    except ValueError as e:
        return f"không dùng token: danh sách {ALLOWED_ROOTS_SOURCE} hỏng — {e}"
    if roots is None:
        return None
    try:
        cwd = Path.cwd().resolve()
    except (OSError, RuntimeError) as e:
        return f"không dùng token: không xác định được thư mục đang đứng ({e.__class__.__name__})"
    if any(is_under(_nfc(cwd), _nfc(r)) for r in roots):
        return None
    return (f"không dùng token: thư mục {cwd} không nằm trong danh sách {ALLOWED_ROOTS_SOURCE} của máy này. "
            "Chạy từ một thư mục trong danh sách; agent thì báo người dùng, không tự đổi thư mục hay sửa danh sách")


def _token_raw() -> tuple[str, str]:
    """(chuỗi thô, nguồn) — nguồn là "env", tên file, hoặc "" khi chưa dán. Ngoài danh sách → in lý do, thoát mã 4."""
    reason = access_problem()
    if reason:
        print(reason, file=sys.stderr, flush=True)
        raise TokenNotAllowed(reason)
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
