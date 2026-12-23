# Trách nhiệm và nội dung quy trình (quy tắc 8–10)

Đọc trước khi gọi `f3_role_duties`, `f3_step_actors`, `f3_role_impact`, `f3_version`, `list_deferred_issues`.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| Chức danh VT### → trách nhiệm trong quy trình (bước, R/A/C/I, biểu mẫu, SLA) | `f3_role_duties {vt}` | `python ssb.py duties VT008` |
| Bước của quy trình → ai làm / duyệt / được hỏi / được báo | `f3_step_actors {f3_id, step?}` | `python ssb.py steps QT_TCNS_01 --step B1` |
| Biểu mẫu / văn bản → những bước dùng nó + ai làm | `f3_step_actors {form}` | `python ssb.py steps --form BM.TCNS.07` |
| Đổi chức danh VT### → quy trình, combo, đơn vị bị ảnh hưởng | `f3_role_impact {vt}` | `python ssb.py impact VT008` |
| **Toàn văn một quy trình** (12 mục: mục đích, phạm vi, bước, KPI, biểu mẫu, checklist…, kèm bìa + chữ ký các mốc) — bản đang hiệu lực hoặc theo `seq` | `f3_version {f3_id, seq?, flowchart?}` | `python ssb.py version QT_TCNS_01 [--seq 1]` |
| **Sổ tồn đọng dữ liệu** — vấn đề dữ liệu QA đã ghi nhận để rà sau (tra trước khi báo lỗi một QT/DOC/vị trí) | `list_deferred_issues` | `python ssb.py deferred` |

## Quy tắc

8. **Trách nhiệm trong quy trình (`f3_role_duties` / `f3_step_actors` / `f3_role_impact`)** — chỉ gồm quy trình **đã thừa nhận** (qua R2) hoặc **ban hành**; quy trình nháp không có qua các tool này (xem ở F3 Registry; ngoại lệ có quyền: `f3_flow` / `f3_flow_steps` — mục 11, 12). Đọc kết quả:
   - `label`: `da_thua_nhan` (bản đã được TGĐ ký lưu đồ, chưa ban hành toàn văn) · `ban_hanh` (bản ban hành). Luôn nói rõ nhãn khi trả lời.
   - Mỗi dòng có `via`: `direct` (ô RACI ghi thẳng mã) · `unit:DVxx` (vị trí là trưởng đơn vị được ghi) · `combo:<nhóm>` (thuộc nhóm tĩnh, vd. GVMN) · `rule:<nhóm>` (vai tương đối GĐB/TBP/QLTT). Dòng `rule` là **câu trả lời có điều kiện** — trích nguyên `condition`, vd. «là GĐB khi đối tượng thuộc DV12»; không nói như trách nhiệm cố định. `varies: true` = khác nhau theo cơ sở.
   - Cột R/A/C/I là `null` / có trong `raci_unknown` = **không rõ** (bản lưu thiếu dữ liệu) — nói «không rõ», **không** nói «không ai».
   - Cờ: `live_changed` = bản đang soạn đã sửa sau mốc (trả lời theo bản đã ký, nhắc có thể đang đổi) · `dang_sua_lai` = quy trình đang được trả về sửa, bản trả là bản đã thừa nhận trước đó.
   - Tra theo cơ sở: kết quả là mã chức danh (VT###), không phải người cụ thể; người giữ vị trí xem ở hệ thống nhân sự.
9. **Toàn văn quy trình (`f3_version`)** — chỉ bản đã thừa nhận/ban hành (nháp không có); `nhan` cùng nghĩa `label` ở trên. Trả `core` (nội dung 12 mục), `signatures` (người ký + thời điểm từng mốc), `versions` (mọi phiên bản của quy trình). Trả lời nội dung quy trình thì **trích từ `core`**, nói rõ phiên bản (`seq`) và nhãn; không thêm bước/biểu mẫu không có trong `core`.
   - Chỉ xin `flowchart: true` khi thật cần lưu đồ (nặng, toàn tọa độ).
   - Mục tài liệu ghi `(tài liệu hạn chế)` = token của bạn không được xem văn bản đó — nói vậy, **không đoán** tên.
   - Lỗi «chưa có phiên bản đã thừa nhận/ban hành» → quy trình còn nháp; hướng dẫn xem ở F3 Registry.
10. **Sổ tồn đọng (`list_deferred_issues`)** (SSB ADR-090) — cả sổ, mục mới nhất trước; mỗi mục `id` (TD-####), `issue` (một ô chữ tự do — mã QT/DOC/vị trí viết thẳng trong đó), `raised_at`, `updated_at`. Không có trạng thái đóng/mở: mục còn trong sổ ≠ chưa xử lý. Trước khi báo «dữ liệu sai» về một đối tượng, tìm mã của nó trong `issue` — có rồi thì dẫn `TD-####` thay vì báo lại. Ghi sổ chỉ QA làm trên SSB, không qua kênh này.

## Ví dụ

- «RACI: Giáo viên bộ môn thực hiện» → `resolve_combo {token: "GVBM"}` → «Giáo viên Bộ môn».
- «GĐ Ban TCNS phải duyệt những gì?» → `resolve_role {label: "Giám đốc Ban Tổ chức - Nhân sự"}` → VT008 → `f3_role_duties {vt: "VT008"}` → lọc `letter = "A"`, nhóm theo quy trình, tách dòng `direct` với dòng có điều kiện.
- «Phiếu BM.TCNS.07 dùng ở bước nào, ai ký?» → `f3_step_actors {form: "BM.TCNS.07"}` → liệt kê quy trình/bước + R và A.
- «QT_TCNS_01 có đang bị ghi nhận vấn đề dữ liệu nào không?» → `list_deferred_issues` → lọc mục có «QT_TCNS_01» trong `issue` → trích `TD-####` + nội dung.
- «Quy trình QT_TCNS_01 có những bước nào, KPI là gì?» → `f3_version {f3_id: "QT_TCNS_01"}` → đọc `core.steps` (mã bước + tên + đầu vào/đầu ra) và `core.kpi`; ghi «phiên bản seq N, đã thừa nhận/ban hành».
