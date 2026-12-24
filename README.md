# SSB Lookup (ssb_lookup)

Tên cũ `ssb-agent-kit` · repo public dùng chung cho tổ chức `Sky-Line-System-Blueprint` và các ban dùng vỏ `workspace`.

Cho **agent AI** (Cursor, Claude Code) hỏi thẳng **SSB** — cơ cấu tổ chức (đơn vị DV###, chức danh VT###, cấp bậc), sổ văn bản DOC, biểu mẫu BM, sổ việc của phòng, trạng thái hệ thống. Chỉ đọc, trừ sổ việc: agent ghi sổ việc qua MCP theo hai lượt, người dùng xem trước và đồng ý thì mới ghi (SKILL quy tắc 17). Chỉ dùng Python chuẩn (≥ 3.10), không cài thêm gì.

## Cài (3 bước, một lần)

1. `git clone https://github.com/Sky-Line-System-Blueprint/ssb_lookup.git` (repo public — không cần quyền; quyền đọc dữ liệu nằm ở **token**).
2. Xin sysadmin **token kênh máy** (SSB Governance `https://ssb-gov.skylineschool.edu.vn` → tab **Kênh máy** → «Token kênh máy — theo người» → **Copy**). Trong thư mục kit chạy `python ssb.py setup`, dán token khi được hỏi (không hiện chữ). Token lưu ở `~/.ssb/machine_token.txt` (Windows: `C:\Users\<tên>\.ssb\`) — **một chỗ cho cả máy**: f3_builder, ssb_documentation và các repo khác đọc chung, không dán lại. Máy đã dán vào `machine_token.local.txt` cạnh `ssb.py` từ trước: `setup` tự chép sang chỗ chung. Kiểm:
   ```
   python ssb.py check
   ```
   Phải thấy `quyền : OK — đọc được bằng token`.
3. Đăng ký MCP `ssb` **một lần cho mọi thư mục** bằng đúng dòng `setup` in ra (đường dẫn tuyệt đối tới `ssb_mcp_bridge.py` của kit):
   - **Claude Code**: `claude mcp add ssb --scope user -- python "<thư mục kit>/ssb_mcp_bridge.py"`.
   - **Cursor**: gộp khối `mcpServers.ssb` mà `setup` in vào `~/.cursor/mcp.json` → khởi động lại Cursor → **Settings → MCP**: `ssb` xanh.

   Mở thư mục kit hay repo công việc nào cũng có server `ssb` (thư mục kit còn tự khai qua `.mcp.json` / `.cursor/mcp.json`).

Xong — hỏi agent tự nhiên: «mã chức danh giám đốc ban tổ chức nhân sự?», «có quy chế lương không, còn hiệu lực không?». Agent làm theo skill `.claude/skills/ssb-lookup/SKILL.md` (Cursor: rule `.cursor/rules/ssb_lookup.mdc`).

## Chuyển từ `ssb-agent-kit` cũ

Repo đổi tên từ `ssb-agent-kit` thành `ssb_lookup`; GitHub tự chuyển hướng link cũ. Máy đã cài:

- **Token giữ nguyên** ở `~/.ssb/machine_token.txt`, không cần `setup` lại.
- Đổi remote: `git remote set-url origin https://github.com/Sky-Line-System-Blueprint/ssb_lookup.git` rồi `git pull` (hoặc clone mới).
- Nếu đổi tên thư mục cục bộ (`ssb-agent-kit` → `ssb_lookup`): sửa đường dẫn tuyệt đối tới `ssb_mcp_bridge.py` trong MCP đã đăng ký (Claude Code: `claude mcp remove ssb --scope user` rồi chạy lại dòng `setup` in ra; Cursor: `~/.cursor/mcp.json`).
- Skill cũ `ssb` và rule `ssb.mdc` đã gỡ; máy còn bản chép `.claude/skills/ssb/` cũ thì dời ra ngoài, dùng `ssb-lookup`. MCP server vẫn tên `ssb`.

## Thành phần

| File | Vai trò |
|---|---|
| `~/.ssb/machine_token.txt` | Token kênh máy (chỉ `python ssb.py setup` ghi; mọi repo trên máy đọc chung). Repo có token riêng của nó (vd. bot chạy tài khoản máy `svc-…` đặt ở `catalog/` của f3_builder) thì token riêng thắng — file chung không thay token của bot |
| `~/.ssb/allowed_roots` | Không bắt buộc. Có tệp này thì kit chỉ dùng token khi chạy từ các thư mục trong đó, xem «Giới hạn thư mục được dùng token» |
| `machine_token.local.txt` / `machine_token.txt` | Cạnh `ssb.py` — vẫn đọc nếu chưa có file chung; `setup` chép sang `~/.ssb/`; legacy `machine_token.txt` — `check` cảnh báo |
| `host.txt` | Địa chỉ SSB (mặc định `https://ssb-gov.skylineschool.edu.vn`, chỉ trong mạng công ty; env `SSB_URL` ghi đè) |
| `ssb_mcp_bridge.py` | Cầu nối MCP stdio → `<host>/mcp` kèm token — Cursor/Claude Code tự khởi động |
| `.cursor/mcp.json`, `.mcp.json` | Khai báo MCP server `ssb` cho Cursor / Claude Code (không chứa bí mật) |
| `ssb.py` | CLI REST (`/api/v1/*`) — cho người hoặc agent chưa bật MCP |
| `ssb_cite.py`, `cite_check.py` | Lệnh `cite-check` — kiểm căn cứ cuối câu trả lời; `cite_check.py` là bản chép hàm kiểm của SSB (sửa ở SSB rồi chép lại) |
| `.claude/skills/ssb-lookup/SKILL.md` (việc ít dùng: `references/`), `.cursor/rules/ssb_lookup.mdc`, `CLAUDE.md` | Hướng dẫn agent dùng đúng tool |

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
python ssb.py x-pair --out pair.json  # sổ «So từng cặp» (người so vs công thức X) — chỉ token qa_admin/analyst
python ssb.py f3b-signals --from 2026-11-01 --out s.json   # tín hiệu sau import core f3_builder — chỉ sysadmin / máy f3b_loop:read
python ssb.py p-sets                                # bộ quy trình P đã phát hành — chỉ token qa_admin
python ssb.py p P2026T-001                          # một P đủ ruột — chỉ token qa_admin
python ssb.py p-role VT008                          # vị trí → có mặt ở P nào, vai gì — chỉ token qa_admin
python ssb.py p-report --out report.json            # báo cáo phát hành bộ P (~500 KB) — chỉ token qa_admin
python ssb.py tasks "báo cáo" --status nop         # sổ việc của phòng — cần token bật sổ việc (ADR-114)
python ssb.py task-events V-0001                     # nhật ký một việc; task-files V-0001: tệp đính kèm
python ssb.py cite-check answer.md                   # kiểm khối căn cứ cuối câu trả lời agent — % chỉ để xem (ADR-105)
python ssb.py get /api/v1                            # danh sách mọi đường REST
```

Dữ liệu lớn → `--out <file>` (ghi UTF-8; trên PowerShell đừng dùng `>`, nó ghi UTF-16).

**Quyền nằm ở token.** Kit liệt kê đủ mọi tool cho mọi người; SSB kiểm quyền của token lúc gọi. Tool ghi «chỉ token …» mà token của bạn chưa có quyền thì trả `HTTP 403` kèm lý do — xin sysadmin cấp quyền, không cần đổi gì trong kit. SSB thêm tool mới thì agent MCP thấy ngay (cầu nối chuyển nguyên danh sách); kit chỉ cập nhật để agent biết khi nào dùng và có lệnh CLI.

## Giới hạn thư mục được dùng token

Máy nào chỉ muốn dùng token từ vài thư mục thì tạo tệp `~/.ssb/allowed_roots` (Windows: `C:\Users\<tên>\.ssb\allowed_roots`, không có đuôi `.txt`), văn bản UTF-8, mỗi dòng một đường dẫn tuyệt đối, không đặt trong nháy. Dòng trống và dòng bắt đầu bằng `#` được bỏ qua; `~` là thư mục người dùng.

```
# chỉ không gian phân tích
~/work/analysis
```

- **Không có tệp:** không giới hạn, như trước nay.
- **Có tệp:** mọi lệnh cần token và cầu nối MCP chỉ chạy khi thư mục đang đứng là một thư mục trong danh sách hoặc nằm bên trong nó. Token lấy từ `SSB_MACHINE_TOKEN` hay từ tệp đều bị kiểm như nhau. Ngoài danh sách: in lý do, thoát mã 4, không đọc token, không gọi SSB.
- Đường dẫn được so sau khi giải liên kết, theo từng thành phần (`/a/b` không khớp `/a/bc`); trên Windows không phân biệt hoa thường, trên macOS và Linux gõ đúng hoa thường.
- **Tệp hỏng thì từ chối hết:** không đọc được, không phải UTF-8, có dòng không phải đường dẫn tuyệt đối, hoặc không còn dòng nào. Muốn bỏ giới hạn thì xóa tệp.
- `python ssb.py check` in danh sách đang áp dụng. `setup` cũng phải chạy từ thư mục trong danh sách: đứng ở đó rồi gọi `python "<thư mục kit>/ssb.py" setup`.

**Cầu nối MCP** xét thư mục mà công cụ AI dùng để bật nó, không phải thư mục kit hay thư mục của tệp đang mở. Kit không đoán được thư mục đó:

- Đăng ký một lần cho mọi thư mục: tiến trình thường nhận thư mục nơi bạn mở công cụ. Mở ngoài danh sách thì server `ssb` báo đỏ, lý do nằm ở nhật ký MCP của công cụ.
- Công cụ bật cầu nối từ một chỗ cố định, chẳng hạn thư mục người dùng: server đỏ ở mọi dự án. Khai `ssb` ở cấp dự án, hoặc đặt thư mục làm việc trong khai báo MCP nếu công cụ có mục đó. Đừng thêm cả thư mục người dùng vào danh sách, vì như vậy gần như không còn giới hạn.
- Thư mục được chốt lúc bật: phiên mở trong danh sách rồi chuyển sang thư mục khác vẫn dùng tiếp server đã bật. Danh sách thì được đọc lại trước mỗi yêu cầu, sửa là có hiệu lực ngay.

Đây là rào chống dùng nhầm chỗ, không phải lớp bảo mật: chương trình chạy dưới cùng tài khoản vẫn tự mở được tệp token hoặc tự đổi thư mục. Repo có mã riêng đọc thẳng `~/.ssb/machine_token.txt` cũng không đi qua phép kiểm này.

## Đo căn cứ câu trả lời (SSB ADR-105)

Agent kết câu trả lời có dữ liệu SSB bằng một khối `can_cu` (SKILL quy tắc 16). `python ssb.py cite-check <file | thư mục>` tra từng căn cứ qua REST: mã phải có thật, đoạn trích phải nằm nguyên văn trong bản ghi SSB. Lệnh in % căn cứ đạt, tách theo loại, kèm lý do từng căn cứ không đạt.

- Con số mang `calibrated: false`: chỉ để xem, không chặn gì, cho tới khi QA hiệu chỉnh.
- Lệnh chỉ đọc. Câu trả lời ở lại máy bạn; kit không gửi câu hỏi hay câu trả lời về SSB.
- Căn cứ DOC hiện chưa đạt được, vì kênh máy chưa trả chữ văn bản.
- **Mẫu hằng tháng:** QA lấy 20 câu trả lời thật mỗi tháng. Người hỏi tự chọn câu muốn đưa vào mẫu, lưu thành `.md` (bỏ phần có thông tin cá nhân) và gửi QA qua kênh nội bộ. QA chạy `cite-check` trên thư mục mẫu và gán nhãn đúng/sai cho từng khẳng định. Đủ mẫu thì QA chốt ngưỡng (bước 7 của ADR-105).

## Sự cố

| Triệu chứng | Xử lý |
|---|---|
| `python ssb.py check` báo `chưa có token` / `sai định dạng` | Chạy `python ssb.py setup` (hoặc `setup --replace`), dán lại bằng nút **Copy** |
| `không dùng token: …` (mã thoát 4), hoặc server `ssb` đỏ trên máy có `~/.ssb/allowed_roots` | Đang chạy từ thư mục ngoài danh sách, hoặc tệp danh sách hỏng; xem «Giới hạn thư mục được dùng token» |
| `HTTP 403` | Chưa dán token, hoặc token sai/thu hồi/đang ngủ (90 ngày không dùng) → báo sysadmin (tab Kênh máy: Kích hoạt lại hoặc cấp mới). SSB chỉ nhận token — không còn cho đọc theo IP |
| `HTTP 403` kèm «chỉ dành cho …», trong khi `python ssb.py check` OK | Token đúng nhưng chưa có quyền dùng tool đó → xin sysadmin cấp quyền cho tài khoản của bạn |
| `Không kết nối được SSB` | Ở văn phòng: kiểm mạng công ty; `host.txt` phải là `https://ssb-gov.skylineschool.edu.vn` (bản kit cũ trỏ `http://192.168.10.182:8765` — `git pull`). Ở ngoài văn phòng: đặt env `SSB_URL` theo địa chỉ sysadmin cung cấp (hoặc sửa `host.txt` trên máy mình) |
| Cursor: server `ssb` đỏ | Mở đúng thư mục repo làm workspace (không phải thư mục cha). Còn đỏ → sửa `args` trong `.cursor/mcp.json` thành đường dẫn tuyệt đối tới `ssb_mcp_bridge.py` |
| `python` không chạy | Cài Python ≥ 3.10; Windows có thể thay `python` bằng `py` trong `.cursor/mcp.json` |

Tài liệu API đầy đủ (máy chủ SSB): `docs/API.md` trong repo SSB. Thiết kế: ADR-069.
