# Bộ quy trình P (quy tắc 13)

Đọc trước khi gọi `p_sets`, `p_get`, `p_role`, `p_report`.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| **Bộ quy trình P đã phát hành** — danh sách bộ (kỳ, lần dựng, nhãn thí điểm, số P); **chỉ token qa_admin** | `p_sets` | `python ssb.py p-sets` |
| **Một P đủ ruột** (bước, RACI, tài liệu, luồng; tên đã đổi trong lõi) — mã `P<kỳ>-<số>`; **chỉ token qa_admin** | `p_get {code, build?}` | `python ssb.py p P2026T-001` |
| **Vị trí VT### trong bộ P** — chủ P, giữ chuỗi, ô R/A/C/I từng bước; **chỉ token qa_admin** | `p_role {vt, ky?, build?}` | `python ssb.py p-role VT008` |
| **Báo cáo phát hành bộ P** (tóm tắt, phát hiện, mục treo đã chấp nhận); **chỉ token qa_admin** | `p_report {ky?, build?}` | `python ssb.py p-report --out report.json` |

## Quy tắc

13. **Bộ quy trình P (`p_sets` / `p_get` / `p_role` / `p_report`)** (SSB ADR-099) — bộ P do engine dựng từ toàn bộ dữ liệu SSB và phát hành theo kỳ; bộ đã phát hành không đổi. Chỉ bộ đã phát hành, không có bản dựng thử. Khác `f3_*`: F3 là hồ sơ từng quy trình, bộ P là bản tổng hợp.
   - Chọn bộ: bỏ `ky` = bộ phát hành gần nhất; `build` phải kèm `ky` (`p_get` lấy kỳ từ mã P). Mã P dạng `P<kỳ>-<số>`, vd. `P2026T-001`.
   - `pilot: true` / `label: "thí điểm"` = bộ chưa phải quy định chính thức — luôn nói rõ khi trả lời. Ghi kèm kỳ và lần dựng (`ky`, `build_no`).
   - `blocked: true` (kèm `blocked_reason`) = P không hiệu lực trong bộ — đừng trích như quy trình đang áp dụng.
   - Tên trong P là **tên lúc dựng**. Có `name_now` = lõi đã đổi tên sau đó; `gone: true` = mã không còn trong lõi. `core_drift` gom cả hai; trả lời thì nêu cả tên lúc dựng lẫn tên nay.
   - `(tài liệu hạn chế)` = tên văn bản bị che — không đoán.
   - `p_role` liệt kê vị trí ghi đích danh (chủ P, giữ chuỗi, R/A/C/I). Vai theo luật (QLTT, GĐB) không gắn mã vị trí nên không có ở đây — nói vậy, đừng kết luận «vị trí không tham gia». `missing: true` = mã vị trí không có trong lõi.
   - `p_report` cỡ vài trăm KB → dùng `python ssb.py p-report --out report.json` rồi đọc file bằng code.

## Ví dụ

- «Bộ P kỳ này có bao nhiêu quy trình, GĐ Ban TCNS làm A ở đâu?» → `p_sets` (kỳ, lần dựng, nhãn thí điểm, `n_ps`) → `resolve_role` ra VT008 → `p_role {vt: "VT008"}` → đọc `raci.A` và `items[].steps` có `as: "A"`; ghi «bộ <kỳ> lần dựng N (thí điểm)».
