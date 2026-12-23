# Phân tích quy trình (quy tắc 11, 12, 14, 15)

Đọc trước khi gọi `f3_flow`, `f3_flow_steps`, `f3_x_log`, `f3_x_core`, `f3_x_pair`, `f3b_signals`.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| **Luồng lưu đồ Mục 9** của quy trình (nút/cạnh — đo độ phức tạp lưu đồ); **chỉ token qa_admin/analyst** | `f3_flow {f3_id?}` | `python ssb.py flow QT_TCNS_01` |
| **RACI + biểu mẫu/tài liệu từng bước** của mọi quy trình (bản nháp, một lần gọi cả lô — phân tích theo vai trò/biểu mẫu/đơn vị, ghép với `f3_flow` theo `node_id`); **chỉ token qa_admin/analyst** | `f3_flow_steps {f3_id?}` | `python ssb.py flow-steps --out steps.json` |
| **Sổ X thử nghiệm** (chỉ số X người soạn F3: dòng E0–E6 nguyên văn, Đ/C/X từng lần lưu/trình/ban hành); **chỉ token qa_admin/analyst** | `f3_x_log {from?, to?, f3_id?, e?, offset?}` | `python ssb.py x-log --from 2026-11-01 --out x.json` |
| **Ảnh core một lần lưu nháp / trình** (theo `content_hash` của dòng sổ X) kèm lưu đồ dựng lại; **chỉ token qa_admin/analyst** | `f3_x_core {f3_id, content_hash}` | `python ssb.py x-core QT_TCNS_01 --hash <hash> --out core.json` |
| **Sổ «So từng cặp»** — mỗi lượt người duyệt so hai quy trình (bên nào soạn khó hơn) và công thức X chọn gì, kèm lý do khi lệch; **chỉ token qa_admin/analyst** | `f3_x_pair {from?, to?, offset?}` | `python ssb.py x-pair --out pair.json` |
| **Tín hiệu sau import core từ f3_builder** — editor sửa gì sau import, audit bắt gì, bị trả vì sao (vòng cải tiến f3_builder); **chỉ token sysadmin hoặc tài khoản máy `f3b_loop:read`** | `f3b_signals {from, to?}` | `python ssb.py f3b-signals --from 2026-11-01 --out s.json` |

## Quy tắc

11. **Luồng lưu đồ (`f3_flow`)** — dữ liệu dẫn xuất từ lần audit gần nhất của **bản nháp** (`audited_hash`), không phải bản đã ký: `nodes {id, label, kind}`, `edges {src, dst, label, dashed, bypass, back, fan}`. `flow: null` = QT chưa được audit lại từ f3_audit 0.4.0 — nói vậy, không suy ra «không có lưu đồ». Bỏ `f3_id` = mọi QT (lớn). Token không phải qa_admin/analyst → lỗi từ chối (xem «Quyền nằm ở token»).
12. **RACI + tài liệu từng bước (`f3_flow_steps`)** — **bản nháp hiện tại**, cùng tập QT với `f3_flow` (cache audit); nói rõ là bản nháp khi trả lời, khác `f3_step_actors` (bản đã ký). Mỗi QT: `f3_id`, `title`, `status`, `flow_current`, `steps[]`; QT không đọc được nằm ở `unavailable`.
   - Mỗi bước `{step, node_id, name, raci, refs}` là một nút lưu đồ; ghép với `f3_flow` theo `node_id` = `nodes[].id`. `flow_current: false` = bản nháp đã sửa sau lần audit, lưu đồ `f3_flow` của QT đó là bản cũ → ghép có thể lệch: báo vậy, đừng ghép im lặng.
   - `raci {R, A, C, I}`: mỗi ô là danh sách `{token, kind, vt, unit?, combo?, abbrev?}` — `kind`: `direct` (ghi thẳng mã) · `unit` (trưởng đơn vị) · `combo` (nhóm tĩnh) · `rule` (vai tương đối, như mục 8) · `other`. `other` có `abbrev: pending_org` = vị trí chưa có trong cây tổ chức, `abbrev: external` = bên ngoài trường; `other` không `abbrev` = chữ tắt chưa được duyệt — đếm riêng, không gán VT.
   - `refs`: mã FM/TL ghi ở bước, `name` lấy từ chính quy trình, kèm `bm` (biểu mẫu) hoặc `doc` (văn bản) nối qua sổ — không có tên DOC trong sổ; cần thì `get_doc {id}`.
   - Cả lô khoảng 1 MB → lấy bằng CLI `python ssb.py flow-steps --out steps.json` rồi đọc file bằng code; đừng gọi MCP không `f3_id` (đổ cả lô vào ngữ cảnh).
14. **Sổ X thử nghiệm (`f3_x_log` / `f3_x_core` / `f3_x_pair`)** (SSB ADR-100) — chỉ số X = C × Đ × share của người soạn F3, công thức ở repo F3_analyze (gói `f3x`); trong thử nghiệm X chỉ để quan sát, nói rõ khi trả lời.
   - `f3_x_log` trả **nguyên văn dòng sổ**, cũ → mới: `e` (E0 mốc đầu · E1 khởi tạo · E2 lưu nháp · E3 trình · E4 duyệt qua · E5 trả về · E6 ban hành), `at` (UTC), `by_user`/`by_display_name`, `content_hash`, `x` (bản ghi f3x; `unavailable` = không tính được), `snapshot` (E2/E3 có ảnh core). Lọc `from`/`to` theo ngày giờ Việt Nam (gồm hai đầu). Mỗi lần một trang 2000 dòng: `truncated: true` thì gọi lại với `offset` = `next_offset`; cần cả sổ thì dùng `python ssb.py x-log --out <file>` (CLI tự gom đủ trang, không đổ vào ngữ cảnh).
   - `f3_x_core {f3_id, content_hash}` trả `core` + `flow` (nút/cạnh lưu đồ, cùng khuôn `f3_flow`) của đúng lần đó — so hai lần liền nhau để biết người soạn đã sửa gì. E2 trước 25/11/2026 không có ảnh (not found). Bản ban hành đọc bằng `f3_version`.
   - `f3_x_pair` trả **nguyên văn dòng sổ cặp** (SSB ADR-100 §9), cũ → mới: `at`, `by_user`/`by_display_name`, `a`/`b` (`f3_id`, `content_hash`, `nguon` = `issued` · `e3` · `e2`, `x` của bên đó), `chon` (`a` · `b` · `ngang` · `khong_so`), `chon_dau` (lựa chọn trước khi «Chọn lại»), `cong_thuc` (`chon`, `nguong`, `phien_ban_goi`, `phien_ban_cau_hinh`), `ly_do` (mã), `ghi_chu`. Lượt `khong_so` không tính vào tỉ lệ khớp. Cùng luật ngày / trang với `f3_x_log`.
   - Tính lại Đ, C trên ảnh cũ: tập mã vị trí/đơn vị lấy theo lõi hôm nay, không phải lúc lưu.
   - Sổ là dữ liệu theo người (mã NV, họ tên) — không đưa ra ngoài.
15. **Tín hiệu sau import (`f3b_signals`)** (SSB ADR-069 amend 26/11) — mỗi bản import core trong cửa sổ ngày (tối đa 120 ngày, 500 mục): `f3b` (commit f3_builder + phiên bản bank đã sinh bản đó), `edits` (chỗ sửa sau import: `sec`, `path`, `old`/`new`, `days` kể từ import), `findings` (mã rule audit), `returns` (trả/từ chối kèm lý do), `status_now`.
   - Đã khử danh tính: không mã NV, họ tên trong chữ bị che thành `[ẩn]`, chỉnh ở bìa chỉ còn `path`. `importer` là hash đổi mỗi lần gọi — chỉ dùng để đếm số người khác nhau trong **một** phản hồi, không ghép giữa hai lần gọi.
   - Bản import trước khi SSB có tool này không có `f3b`/`import_hash`.

## Ví dụ

- «Vị trí nào làm R nhiều nhất trên mọi quy trình, mỗi bước dùng bao nhiêu biểu mẫu?» → `python ssb.py flow-steps --out steps.json` → viết script đọc file: đếm `raci.R[].vt` và `len(refs)` theo bước, tách riêng `other`; nói rõ dữ liệu là bản nháp, QT `flow_current: false` liệt kê riêng.
