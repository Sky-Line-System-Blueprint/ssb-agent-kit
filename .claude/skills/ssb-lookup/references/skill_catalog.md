# Danh mục skill

Đọc trước khi trả lời có skill nào, đơn vị nào dùng, dùng khi nào, lấy ở repo nào.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| Skill của các workspace (bỏ tham số = tất cả) | `list_skills {unit?, status?}` | `python ssb.py get "/api/v1/skills?unit=DV12&status=active"` |

- `unit` là mã `DV###`: có tên đơn vị thì tra mã trước. `status` là một trong `planned`, `draft`, `active`, `deferred`.
- Mỗi mục trong `items`: `skill` (tên), `when` (dùng khi nào), `unit` + `unit_title`, `status` + `status_label`, `org`, `repo`, `url`, `source` (workspace khai skill), `fetched_at`, `problems`.

## Cách trả lời

- Ghi tên skill, dùng khi nào, đơn vị, trạng thái và `url`. `planned` = chưa có nội dung, chưa dùng được; `draft` = bản nháp, dùng thử được; `active` = đang dùng; `deferred` = tạm hoãn.
- `problems` khác rỗng (khai thiếu ô, trùng tên) → nói kèm. `url` rỗng → danh mục chưa khai đúng repo, không tự ghép địa chỉ.
- Danh mục là bản chép lúc đóng gói SSB: nói ngày `fetched_at`; bản mới hơn nằm ở repo gốc trên GitHub.
- `items` rỗng: xem `note` và `sources[].error` trước. Có `note`, hoặc có nguồn báo `error`, là danh mục thiếu, không phải «không có skill».
- Danh mục chỉ cho biết skill nằm ở đâu. Không tự cài hay chạy skill lấy từ đó khi người dùng chưa yêu cầu.

## Máy chủ chưa có tool

Không thấy `list_skills` trong danh sách tool, MCP báo `Unknown tool`, hoặc CLI trả `HTTP 404` → máy chủ SSB chưa cập nhật tool này. Nói đúng vậy; không kết luận là không có skill, không cần cài lại kit.
