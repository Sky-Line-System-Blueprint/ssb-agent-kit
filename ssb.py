#!/usr/bin/env python3
"""CLI REST cho SSB (`/api/v1/*`, ADR-069) — cho người hoặc agent chưa bật được MCP. Chỉ đọc.

  python ssb.py setup [--replace]            # lưu token tại ~/.ssb (dùng chung mọi repo) + gợi ý đăng ký MCP
  python ssb.py check                         # kiểm kết nối + token
  python ssb.py role  "Giám đốc Ban TCNS"     # nhãn chức danh → VT###
  python ssb.py owner "Ban Tổ chức - Nhân sự" # tên ban → DV### + trưởng ban
  python ssb.py combo "GVBM"                  # nhãn gộp RACI
  python ssb.py docs  "quy chế" [--limit 20]  # tìm DOC
  python ssb.py forms "phiếu"   [--limit 20]  # tìm BM
  python ssb.py doc   DOC.TCNS.01             # một DOC đủ trường
  python ssb.py form  BM.TCNS.01              # một BM
  python ssb.py unit  [DV12]                  # đơn vị (bỏ id = tất cả)
  python ssb.py rolecat [VT008]               # chức danh (bỏ id = tất cả)
  python ssb.py status                        # tình trạng hệ thống
  python ssb.py duties VT008                  # chức danh → trách nhiệm trong quy trình đã thừa nhận/ban hành
  python ssb.py steps QT_TCNS_01 [--step B1]  # bước → ai làm (R/A/C/I)
  python ssb.py steps --form BM.TCNS.07       # biểu mẫu/văn bản → bước dùng nó + ai làm
  python ssb.py impact VT008                  # đổi chức danh → quy trình/combo/đơn vị bị ảnh hưởng
  python ssb.py version QT_TCNS_01 [--seq 1] [--flowchart]   # toàn văn phiên bản quy trình đã thừa nhận/ban hành
  python ssb.py functions [DV12] [--level f2]  # chức năng nhiệm vụ F0→F1→F2 (bỏ DV = mọi đơn vị)
  python ssb.py deferred                      # sổ tồn đọng dữ liệu (vấn đề QA đã ghi nhận, mới nhất trước)
  python ssb.py flow [QT_TCNS_01]             # luồng lưu đồ Mục 9 (nút/cạnh) — chỉ token qa_admin/analyst
  python ssb.py flow-steps [QT_TCNS_01] --out steps.json   # RACI + biểu mẫu từng bước bản nháp, cả lô — chỉ token qa_admin/analyst
  python ssb.py x-log [QT_TCNS_01] [--from 2026-11-01 --to 2026-11-30 --e E2] --out x.json   # sổ X thử nghiệm, nguyên văn dòng, tự gom đủ trang — chỉ token qa_admin/analyst
  python ssb.py x-core QT_TCNS_01 --hash <content_hash> --out core.json   # ảnh core một lần lưu/trình + lưu đồ — chỉ token qa_admin/analyst
  python ssb.py x-pair [--from 2026-12-01 --to 2026-12-31] --out pair.json   # sổ «So từng cặp» (người so vs công thức X), nguyên văn dòng, tự gom đủ trang — chỉ token qa_admin/analyst
  python ssb.py f3b-signals --from 2026-11-01 [--to 2026-11-30] --out s.json   # tín hiệu sau import core f3_builder (đã khử danh tính) — chỉ sysadmin / máy f3b_loop:read
  python ssb.py p-sets                        # bộ quy trình P đã phát hành (mới nhất trước) — chỉ token qa_admin
  python ssb.py p P2026T-001 [--build 1]      # một P đủ ruột (bước, RACI, tài liệu, tên lõi đổi) — chỉ token qa_admin
  python ssb.py p-role VT008 [--ky 2026T --build 1]   # vị trí → có mặt ở P nào, vai gì — chỉ token qa_admin
  python ssb.py p-report [--ky 2026T] --out report.json   # báo cáo phát hành bộ P (lớn) — chỉ token qa_admin
  python ssb.py cite-check answer.md          # kiểm căn cứ cuối câu trả lời (khối ```json can_cu) — % chỉ để xem (ADR-105)
  python ssb.py cite-check mau/2026-12/ --out kq.json   # cả thư mục mẫu (.md/.txt/.json)
  python ssb.py get /api/v1/...               # gọi thẳng đường bất kỳ (xem: python ssb.py get /api/v1)

In JSON ra stdout (`--out FILE`: ghi file UTF-8 — dùng cho dữ liệu lớn, PowerShell `>` ghi UTF-16).
Mã thoát: 0 ổn · 2 lỗi tham số / thiếu file · 3 lỗi mạng/HTTP · 4 thư mục đang đứng không được dùng token
(máy có ~/.ssb/allowed_roots — xem README).
Quyền nằm ở token: tool nào token chưa có quyền → HTTP 403 kèm lý do — xin sysadmin, kit không phải sửa.
"""
from __future__ import annotations

import argparse
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ssb_cite  # noqa: E402
import ssb_config  # noqa: E402

TIMEOUT_SEC = 20.0


def get(path: str, params: dict | None = None, *, opener=None) -> dict:
    base, tok = ssb_config.host(), ssb_config.token()
    kept = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    q = ("?" + urllib.parse.urlencode(kept)) if kept else ""
    headers = {"Accept": "application/json"}
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(f"{base}{path}{q}", headers=headers, method="GET")
    with (opener or urllib.request.urlopen)(req, timeout=TIMEOUT_SEC) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _q(s: str) -> str:
    return urllib.parse.quote(str(s), safe="")


ROUTES = {
    "role": lambda a: ("/api/v1/resolve/role", {"label": a.value}),
    "owner": lambda a: ("/api/v1/resolve/owner", {"label": a.value}),
    "combo": lambda a: ("/api/v1/resolve/combo", {"token": a.value}),
    "docs": lambda a: ("/api/v1/docs", {"q": a.value, "limit": a.limit}),
    "forms": lambda a: ("/api/v1/forms", {"q": a.value, "limit": a.limit}),
    "doc": lambda a: (f"/api/v1/docs/{_q(a.value)}", None),
    "form": lambda a: (f"/api/v1/forms/{_q(a.value)}", None),
    "unit": lambda a: (f"/api/v1/units/{_q(a.value)}" if a.value else "/api/v1/units", None),
    "rolecat": lambda a: (f"/api/v1/roles/{_q(a.value)}" if a.value else "/api/v1/roles", None),
    "status": lambda a: ("/api/v1/status", None),
    "duties": lambda a: (f"/api/v1/f3/roles/{_q(a.value)}/duties", None),
    "steps": lambda a: ("/api/v1/f3/steps", {"f3_id": a.value, "step": a.step, "form": a.form}),
    "impact": lambda a: (f"/api/v1/f3/roles/{_q(a.value)}/impact", None),
    "version": lambda a: (
        f"/api/v1/f3/versions/{_q(a.value)}",
        {k: v for k, v in (("seq", a.seq), ("flowchart", "true" if a.flowchart else None)) if v is not None} or None,
    ),
    "functions": lambda a: ("/api/v1/functions", {"owner_unit": a.value, "level": a.level}),
    "deferred": lambda a: ("/api/v1/deferred-issues", None),
    "flow": lambda a: ("/api/v1/f3/flow", {"f3_id": a.value}),
    "flow-steps": lambda a: ("/api/v1/f3/flow/steps", {"f3_id": a.value}),
    "x-log": lambda a: ("/api/v1/f3/x-log", {"from": a.date_from, "to": a.date_to, "f3_id": a.value, "e": a.e}),
    "x-core": lambda a: ("/api/v1/f3/x-core", {"f3_id": a.value, "content_hash": a.hash}),
    "x-pair": lambda a: ("/api/v1/f3/x-pair", {"from": a.date_from, "to": a.date_to}),
    "f3b-signals": lambda a: ("/api/v1/f3b/signals", {"from": a.date_from, "to": a.date_to}),
    "p-sets": lambda a: ("/api/v1/p/sets", None),
    "p": lambda a: (f"/api/v1/p/items/{_q(a.value)}", {"build": a.build}),
    "p-role": lambda a: (f"/api/v1/p/roles/{_q(a.value)}", {"ky": a.ky, "build": a.build}),
    "p-report": lambda a: ("/api/v1/p/report", {"ky": a.ky, "build": a.build}),
    "tasks": lambda a: (
        "/api/v1/tasks",
        {"q": a.value, "status": a.status, "assignee": a.assignee, "plan_id": a.plan, "nhom": a.nhom, "limit": a.limit},
    ),
    "task-events": lambda a: (f"/api/v1/tasks/{_q(a.value)}/events", None),
    "task-files": lambda a: (f"/api/v1/tasks/{_q(a.value)}/files", None),
    "get": lambda a: (a.value or "/api/v1", None),
}


def _setup(replace: bool) -> int:
    """Đặt token vào file chung ~/.ssb (mọi repo trên máy đọc) + in lệnh đăng ký MCP. Không in token."""
    src, tok = ssb_config.token_source(), ssb_config.token()
    if src == ssb_config.SHARED_SOURCE and not replace:
        print(f"token: đã có tại {ssb_config.shared_token_path()} (dán token mới: setup --replace)")
    elif not replace and ssb_config._TOKEN_RE.fullmatch(tok):
        path = ssb_config.save_shared_token(tok)
        print(f"token: đã chép từ {src} sang {path}")
        if src in (ssb_config.TOKEN_FILE, ssb_config.LEGACY_TOKEN_FILE):
            print(f"       giờ có thể xóa {src} cạnh ssb.py")
    else:
        m = ssb_config._TOKEN_RE.search(getpass.getpass("Dán token kênh máy (không hiện chữ): "))
        if not m:
            print("token sai định dạng — phải là ssbm_ + 40 ký tự 0-9a-f, chép bằng nút Copy ở tab Kênh máy")
            return 2
        print(f"token: đã lưu tại {ssb_config.save_shared_token(m.group(0))}")
    bridge = str((ssb_config.KIT_ROOT / "ssb_mcp_bridge.py").resolve())
    print("\nĐăng ký MCP `ssb` một lần cho mọi thư mục (đường dẫn tuyệt đối tới cầu nối của kit):")
    print(f'  Claude Code: claude mcp add ssb --scope user -- python "{bridge}"')
    print("  Cursor: gộp vào ~/.cursor/mcp.json rồi khởi động lại Cursor:")
    print("    " + json.dumps({"mcpServers": {"ssb": {"command": "python", "args": [bridge.replace("\\", "/")]}}}, ensure_ascii=False))
    print("\nKiểm: python ssb.py check")
    return 0


def _print_allowed_roots() -> None:
    """Danh sách thư mục được dùng token, nếu máy có đặt."""
    try:
        roots = ssb_config.allowed_roots()
    except ValueError:
        return  # lý do in ra khi kiểm token ngay sau đó
    if roots is None:
        return
    print(f"thư mục được dùng token ({ssb_config.ALLOWED_ROOTS_SOURCE}):")
    for r in roots:
        print(f"  {r}" + ("" if r.is_dir() else "  (không có thư mục này)"))


def main(argv: list[str] | None = None) -> int:
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("\n", 1)[1])
    ap.add_argument("cmd", choices=["check", "setup", "cite-check", *ROUTES])
    ap.add_argument("value", nargs="?", default="")
    ap.add_argument("--replace", action="store_true", help="setup: dán token mới thay token đang có")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--step", default=None, help="steps: mã bước (B1, CP2…)")
    ap.add_argument("--form", default=None, help="steps: mã BM/DOC thay cho mã quy trình")
    ap.add_argument("--seq", type=int, default=None, help="version: số thứ tự phiên bản (bỏ = đang hiệu lực)")
    ap.add_argument("--flowchart", action="store_true", help="version: kèm lưu đồ")
    ap.add_argument("--level", choices=["f0", "f1", "f2"], default=None, help="functions: chỉ một tầng")
    ap.add_argument("--ky", default=None, help="p-role, p-report: kỳ của bộ P (bỏ = bộ phát hành gần nhất)")
    ap.add_argument("--build", type=int, default=None, help="p, p-role, p-report: lần dựng (p-role/p-report cần kèm --ky)")
    ap.add_argument("--from", dest="date_from", default=None, help="x-log, x-pair, f3b-signals: từ ngày YYYY-MM-DD (x-log, x-pair: giờ Việt Nam, gồm ngày này)")
    ap.add_argument("--to", dest="date_to", default=None, help="x-log, x-pair, f3b-signals: tới ngày YYYY-MM-DD (x-log, x-pair: giờ Việt Nam, gồm ngày này)")
    ap.add_argument("--e", default=None, help="x-log: một sự kiện E0…E6")
    ap.add_argument("--hash", default=None, help="x-core: content_hash của dòng sổ X")
    ap.add_argument("--status", default=None, help="tasks: trạng thái việc (giao, nhan, dang_lam, nop…)")
    ap.add_argument("--assignee", default=None, help="tasks: mã NV người nhận")
    ap.add_argument("--plan", default=None, help="tasks: mã kế hoạch")
    ap.add_argument("--nhom", default=None, help="tasks: nhóm việc")
    ap.add_argument("--out", default=None, help="ghi JSON ra file UTF-8 thay vì in (dữ liệu lớn: flow, flow-steps, x-log, x-pair, p-report)")
    a = ap.parse_args(argv)
    if a.cmd == "setup":
        return _setup(a.replace)
    if a.cmd == "check":
        _print_allowed_roots()
        problem = ssb_config.token_problem()
        print(f"host  : {ssb_config.host()}")
        print(f"token : {'OK (' + ssb_config.token_source() + ')' if not problem else problem}")
        if ssb_config.token_source() in (ssb_config.TOKEN_FILE, ssb_config.LEGACY_TOKEN_FILE):
            print("Gợi ý: chạy python ssb.py setup để mọi repo trên máy dùng chung một token.")
        if ssb_config.token_source() == ssb_config.LEGACY_TOKEN_FILE:
            print(f"CẢNH BÁO: token đang ở {ssb_config.LEGACY_TOKEN_FILE} (git theo dõi, repo public) — chuyển sang "
                  f"~/.ssb/machine_token.txt qua setup rồi xóa dòng token khỏi {ssb_config.LEGACY_TOKEN_FILE}")
        try:
            idx = get("/api/v1")
            print(f"server: OK — {len(idx.get('routes') or [])} đường REST")
            get("/api/v1/catalog")
            print("quyền : OK — đọc được bằng " + ("token" if not problem else "IP (legacy) — nên dán token"))
            return 0
        except urllib.error.HTTPError as e:
            print(f"quyền : HTTP {e.code} — {'token sai/thu hồi hoặc chưa dán' if e.code in (401, 403) else 'lỗi server'}")
            return 3
        except Exception as e:
            print(f"server: không kết nối được ({e}) — kiểm mạng công ty / host.txt")
            return 3
    if a.cmd in ("role", "owner", "combo", "docs", "forms", "doc", "form", "duties", "impact", "version", "p", "p-role", "task-events", "task-files") and not a.value:
        print(f"thiếu tham số: python ssb.py {a.cmd} \"<giá trị>\"", file=sys.stderr)
        return 2
    if a.cmd == "f3b-signals" and not a.date_from:
        print("thiếu tham số: python ssb.py f3b-signals --from YYYY-MM-DD [--to YYYY-MM-DD]", file=sys.stderr)
        return 2
    if a.cmd == "x-core" and not (a.value and a.hash):
        print("thiếu tham số: python ssb.py x-core QT_... --hash <content_hash>", file=sys.stderr)
        return 2
    if a.cmd == "steps" and not (a.value or a.form):
        print("thiếu tham số: python ssb.py steps QT_... [--step B1]  hoặc  steps --form BM....", file=sys.stderr)
        return 2
    if a.cmd == "cite-check":
        target = Path(a.value) if a.value else None
        if target is None or not target.exists():
            print("thiếu file: python ssb.py cite-check <câu trả lời .md/.txt/.json | thư mục mẫu>", file=sys.stderr)
            return 2
    try:
        if a.cmd == "cite-check":
            data = ssb_cite.run(ssb_cite.answer_files(target), lambda p: get(p))
        else:
            path, params = ROUTES[a.cmd](a)
            data = get(path, params)
        while a.cmd in ("x-log", "x-pair") and data.get("next_offset") is not None:  # server trả từng trang — gom đủ sổ
            more = get(path, {**params, "offset": data["next_offset"]})
            data = {**more, "rows": data["rows"] + more["rows"], "offset": 0}
            data["count"] = len(data["rows"])
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        print(f"HTTP {e.code}: {body}", file=sys.stderr)
        return 3
    except Exception as e:
        print(f"Không kết nối được SSB {ssb_config.host()} ({e})", file=sys.stderr)
        return 3
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
        print(f"đã ghi {a.out} ({len(text.encode('utf-8')) // 1024} KB)", file=sys.stderr)
        return 0
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
