# SSB Agent Kit

Cho **agent AI** (Cursor, Claude Code) hỏi thẳng **SSB** — cơ cấu tổ chức (đơn vị DV###, chức danh VT###, cấp bậc), sổ văn bản DOC, biểu mẫu BM, trạng thái hệ thống. Chỉ đọc. Chỉ dùng Python chuẩn (≥ 3.10), không cài thêm gì.

## Cài (3 bước, một lần)

1. `git clone https://github.com/Sky-Line-System-Blueprint/ssb-agent-kit.git` (repo public — không cần quyền; quyền đọc dữ liệu nằm ở **token**).
2. Xin sysadmin **token kênh máy**: SSB Governance `https://ssb-gov.skylineschool.edu.vn` → tab **Kênh máy** → «Token kênh máy — theo người» → bấm **Copy**. Tạo file `machine_token.local.txt` cạnh `ssb.py`, dán token vào một dòng, lưu (git bỏ qua file này — repo public, token không lọt vào commit). Kiểm:
   ```
   python ssb.py check
   ```
   Phải thấy `quyền : OK — đọc được bằng token`.
3. Mở thư mục repo bằng agent:
   - **Cursor**: File → Open Folder → thư mục này → **Settings → MCP**: server `ssb` xanh (đọc `.cursor/mcp.json`). Khởi động lại Cursor nếu vừa dán token.
   - **Claude Code**: `claude` trong thư mục này → chấp nhận server `ssb` từ `.mcp.json` (hoặc `claude mcp add ssb -- python ssb_mcp_bridge.py`).

Xong — hỏi agent tự nhiên: «mã chức danh giám đốc ban tổ chức nhân sự?», «có quy chế lương không, còn hiệu lực không?». Agent làm theo skill `.claude/skills/ssb/SKILL.md` (Cursor: rule `.cursor/rules/ssb.mdc`).

## Thành phần

| File | Vai trò |
|---|---|
| `machine_token.local.txt` | Token của bạn (tự tạo, dán 1 lần; `.gitignore` bỏ qua) |
| `machine_token.txt` | File mẫu cũ — máy đã dán token ở đây vẫn chạy, nhưng `check` nhắc chuyển sang `machine_token.local.txt` |
| `host.txt` | Địa chỉ SSB (mặc định `https://ssb-gov.skylineschool.edu.vn`, chỉ trong mạng công ty; env `SSB_URL` ghi đè) |
| `ssb_mcp_bridge.py` | Cầu nối MCP stdio → `<host>/mcp` kèm token — Cursor/Claude Code tự khởi động |
| `.cursor/mcp.json`, `.mcp.json` | Khai báo MCP server `ssb` cho Cursor / Claude Code (không chứa bí mật) |
| `ssb.py` | CLI REST (`/api/v1/*`) — cho người hoặc agent chưa bật MCP |
| `ssb_cite.py`, `cite_check.py` | Lệnh `cite-check` — kiểm căn cứ cuối câu trả lời; `cite_check.py` là bản chép hàm kiểm của SSB (sửa ở SSB rồi chép lại) |
| `.claude/skills/ssb/SKILL.md`, `.cursor/rules/ssb.mdc`, `CLAUDE.md` | Hướng dẫn agent dùng đúng tool |

## CLI nhanh

```
python ssb.py role  "Giám đốc Ban Tổ chức nhân sự"   # → VT###
python ssb.py owner "Ban Tổ chức - Nhân sự"          # → DV### + trưởng ban
python ssb.py combo "GVBM"                           # → nhãn gộp RACI
python ssb.py docs  "quy chế"                        # tìm văn bản
python ssb.py doc   DOC.TCNS.01                      # một văn bản đủ trường
python ssb.py forms "phiếu"                          # tìm biểu mẫu
python ssb.py status                                 # tình trạng hệ thống
python ssb.py duties VT008                           # chức danh → trách nhiệm trong quy trình
python ssb.py steps --form BM.TCNS.07                # biểu mẫu → bước dùng nó + ai làm
python ssb.py impact VT008                           # đổi chức danh → ảnh hưởng tới đâu
python ssb.py version QT_TCNS_01                     # toàn văn quy trình (bản đang hiệu lực; --seq N bản cũ)
python ssb.py functions DV12                         # chức năng nhiệm vụ F0→F1→F2 của một ban (--level f2: chỉ một tầng)
python ssb.py deferred                               # sổ tồn đọng dữ liệu — vấn đề QA đã ghi nhận để rà sau
python ssb.py flow QT_TCNS_01                        # luồng lưu đồ Mục 9 (nút/cạnh) — chỉ token qa_admin/analyst
python ssb.py flow-steps --out steps.json            # RACI + biểu mẫu từng bước mọi quy trình (bản nháp, ~1 MB) — chỉ token qa_admin/analyst
python ssb.py x-log --from 2026-11-01 --out x.json  # sổ X thử nghiệm (nguyên văn dòng) — chỉ token qa_admin/analyst
python ssb.py x-core QT_TCNS_01 --hash <hash> --out core.json   # ảnh core một lần lưu/trình + lưu đồ — chỉ token qa_admin/analyst
python ssb.py f3b-signals --from 2026-11-01 --out s.json   # tín hiệu sau import core f3_builder — chỉ sysadmin / máy f3b_loop:read
python ssb.py p-sets                                # bộ quy trình P đã phát hành — chỉ token qa_admin
python ssb.py p P2026T-001                          # một P đủ ruột — chỉ token qa_admin
python ssb.py p-role VT008                          # vị trí → có mặt ở P nào, vai gì — chỉ token qa_admin
python ssb.py p-report --out report.json            # báo cáo phát hành bộ P (~500 KB) — chỉ token qa_admin
python ssb.py cite-check answer.md                   # kiểm khối căn cứ cuối câu trả lời agent — % chỉ để xem (ADR-105)
python ssb.py get /api/v1                            # danh sách mọi đường REST
```

Dữ liệu lớn → `--out <file>` (ghi UTF-8; trên PowerShell đừng dùng `>`, nó ghi UTF-16).

**Quyền nằm ở token.** Kit liệt kê đủ mọi tool cho mọi người; SSB kiểm quyền của token lúc gọi. Tool ghi «chỉ token …» mà token của bạn chưa có quyền thì trả `HTTP 403` kèm lý do — xin sysadmin cấp quyền, không cần đổi gì trong kit. SSB thêm tool mới thì agent MCP thấy ngay (cầu nối chuyển nguyên danh sách); kit chỉ cập nhật để agent biết khi nào dùng và có lệnh CLI.

## Đo căn cứ câu trả lời (SSB ADR-105)

Agent kết câu trả lời có dữ liệu SSB bằng một khối `can_cu` (SKILL quy tắc 16). `python ssb.py cite-check <file | thư mục>` tra từng căn cứ qua REST: mã phải có thật, đoạn trích phải nằm nguyên văn trong bản ghi SSB. Lệnh in % căn cứ đạt, tách theo loại, kèm lý do từng căn cứ không đạt.

- Con số mang `calibrated: false`: chỉ để xem, không chặn gì, cho tới khi QA hiệu chỉnh.
- Lệnh chỉ đọc. Câu trả lời ở lại máy bạn; kit không gửi câu hỏi hay câu trả lời về SSB.
- Căn cứ DOC hiện chưa đạt được, vì kênh máy chưa trả chữ văn bản.
- **Mẫu hằng tháng:** QA lấy 20 câu trả lời thật mỗi tháng. Người hỏi tự chọn câu muốn đưa vào mẫu, lưu thành `.md` (bỏ phần có thông tin cá nhân) và gửi QA qua kênh nội bộ. QA chạy `cite-check` trên thư mục mẫu và gán nhãn đúng/sai cho từng khẳng định. Đủ mẫu thì QA chốt ngưỡng (bước 7 của ADR-105).

## Sự cố

| Triệu chứng | Xử lý |
|---|---|
| `python ssb.py check` báo `chưa có token` / `sai định dạng` | Dán lại bằng nút **Copy** (một dòng, `ssbm_` + 40 ký tự, không thêm gì) |
| `HTTP 403` | Chưa dán token, hoặc token sai/thu hồi/đang ngủ (90 ngày không dùng) → báo sysadmin (tab Kênh máy: Kích hoạt lại hoặc cấp mới). SSB chỉ nhận token — không còn cho đọc theo IP |
| `HTTP 403` kèm «chỉ dành cho …», trong khi `python ssb.py check` OK | Token đúng nhưng chưa có quyền dùng tool đó → xin sysadmin cấp quyền cho tài khoản của bạn |
| `Không kết nối được SSB` | Ở văn phòng: kiểm mạng công ty; `host.txt` phải là `https://ssb-gov.skylineschool.edu.vn` (bản kit cũ trỏ `http://192.168.10.182:8765` — `git pull`). Ở ngoài văn phòng: đặt env `SSB_URL` theo địa chỉ sysadmin cung cấp (hoặc sửa `host.txt` trên máy mình) |
| Cursor: server `ssb` đỏ | Mở đúng thư mục repo làm workspace (không phải thư mục cha). Còn đỏ → sửa `args` trong `.cursor/mcp.json` thành đường dẫn tuyệt đối tới `ssb_mcp_bridge.py` |
| `python` không chạy | Cài Python ≥ 3.10; Windows có thể thay `python` bằng `py` trong `.cursor/mcp.json` |

Tài liệu API đầy đủ (máy chủ SSB): `docs/API.md` trong repo SSB. Thiết kế: ADR-069.
