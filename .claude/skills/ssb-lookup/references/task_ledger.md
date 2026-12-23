# Sổ việc của phòng (chi tiết quy tắc 17)

Đọc trước khi gọi mọi tool sổ việc: `task_*`, `plan_*`.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| **Sổ việc của phòng** — danh sách việc (mã `V-####`, trạng thái, hạn, cờ quá hạn), nhật ký, tệp đính kèm, gợi ý người/đơn vị khi giao việc; thấy đúng phần người giữ token thấy trên web; **cần token bật sổ việc** | `task_list {status?, assignee?, plan_id?, nhom?, q?, limit?}` · `task_events {id}` · `task_files {id}` · `task_file_get {id, name}` · `task_pick {kind, q?}` | `python ssb.py tasks "<từ khóa>" [--status nop]` · `task-events V-0001` · `task-files V-0001` |
| **Ghi sổ việc** — tạo, sửa, đổi trạng thái, tiến độ, báo lỗi, nhập hàng loạt, đính kèm tệp; tạo, sửa, đóng kế hoạch; **luôn hai lượt (quy tắc 17)**; cần token bật ghi sổ việc | `task_create` · `task_update` · `task_status` · `task_progress` · `task_defect` · `task_import` · `task_file_add` · `plan_create` · `plan_update` · `plan_close` | — (chỉ MCP) |

## Chi tiết

- **Lượt 1**: gọi tool **không** kèm `ma`. SSB chưa ghi gì, trả `xem_truoc` (`truoc`, `sau`, `doi` = các trường đổi), `canh_bao` (mỗi mục `ma`, `truong`, `loi`), `base`, `ma`.
- Đưa người dùng xem bằng lời thường: việc nào, đổi gì (từ → thành), và **mọi** dòng `canh_bao` (chép nguyên câu `loi`). Hỏi thẳng «Ghi không?» rồi chờ.
- **Lượt 2** chỉ khi người dùng đồng ý rõ ràng, trong cuộc trò chuyện này, với đúng bản xem trước đó: gọi lại **cùng tool, cùng tham số**, thêm `base` và `ma` của lượt 1. `da_ghi: true` = đã ghi. Đồng ý cho việc này không phải đồng ý cho việc khác: nhiều việc thì xem trước và hỏi từng việc, hoặc gộp một lần bằng `task_import`.
- Người dùng muốn sửa → đổi tham số, làm lại lượt 1. Không tự đổi tham số giữa hai lượt.
- `ma_sai` = tham số lượt 2 khác lượt 1 → làm lại lượt 1. `stale` = việc hoặc kế hoạch vừa có người khác đổi → đọc lại, làm lại lượt 1, hỏi lại người dùng. `busy` = sổ đang bận → thử lại sau chốc lát.
- Lỗi quyền: `so_viec_tat` (token chưa bật sổ việc) · `so_viec_chi_doc` (token chỉ được xem) · `so_viec_access_read` (token kênh máy chỉ đọc) · `so_viec_svc` (tài khoản máy không dùng sổ việc) → nói đúng vậy để người dùng xin sysadmin; không thử đường khác.
- `task_status` nhận `hanh_dong`: `nhan` · `dang_lam` · `nop` · `xac_nhan` · `tra` · `bo`. Trả việc (`tra`) cần `ma_ly_do` + `ghi_chu`: T1 Chưa đạt tiêu chí · T2 Sai so với nguồn · T3 Thiếu minh chứng · T4 Trình bày, câu chữ · T5 Yêu cầu thay đổi (không do người làm) · T6 Khác. Bỏ việc (`bo`) cần `ly_do`.
- Báo lỗi sau nghiệm thu (`task_defect`) cần `ma_ly_do` + `ghi_chu`: L1 Số sai · L2 Sai nghiệp vụ · L3 Thiếu sót · L4 Trình bày · L5 Người làm tự báo. Chọn mã theo lời người dùng; không rõ thì hỏi.
- Đính kèm (`task_file_add`): `noi_dung_base64` tối đa 10 MiB; tệp lớn hơn đưa lên web 8766.
- Sổ việc là dữ liệu theo người — không đưa ra ngoài.

## Ví dụ

- «Trả việc V-0001, thiếu minh chứng: chưa kèm bảng số liệu» → `task_status {id: "V-0001", hanh_dong: "tra", ma_ly_do: "T3", ghi_chu: "chưa kèm bảng số liệu"}` (lượt 1) → báo người dùng: «V-0001 sẽ chuyển nop → tra, lý do T3 · Thiếu minh chứng: chưa kèm bảng số liệu. Ghi không?» → người dùng «ghi» → gọi lại đúng tham số đó, thêm `base`, `ma` (lượt 2) → báo đã ghi. Người dùng im lặng hay nói chuyện khác thì không gọi lượt 2.
