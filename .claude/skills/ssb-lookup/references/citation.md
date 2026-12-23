# Khối căn cứ (chi tiết quy tắc 16)

Đọc trước khi viết khối `can_cu` đầu tiên trong phiên, hoặc khi người dùng muốn kiểm căn cứ.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| **Kiểm căn cứ** một câu trả lời đã lưu (khối `can_cu` — quy tắc 16) hoặc cả thư mục mẫu | — (chỉ CLI) | `python ssb.py cite-check answer.md` |

## Chi tiết

- `loai`: `VT` · `DV` · `DOC` · `BM` · `F3` (`QT_…`, hoặc `QT_…|B3` khi nói về một bước) · `F0`/`F1`/`F2`. `ma` chép đúng mã tool trả, không tự ghép.
- `trich`: chép **nguyên văn** từ kết quả tool cho đúng mã đó (tên vị trí, tên đơn vị, tên bước, tên nhiệm vụ…), ít nhất 3 chữ, không diễn đạt lại; lược giữa chừng thì dùng `…`, không chèn chú thích của mình trong ngoặc vuông (`[1]`, `[sửa đổi]`) vì chữ trong ngoặc cũng phải có nguyên văn. Không có đoạn nào để chép thì để `""` — khi đó chỉ kiểm mã.
- Căn cứ F3 trích từ `f3_version` (`core.steps` của bước được nêu). Căn cứ DOC hiện luôn ra «chưa có chữ» khi kiểm vì kênh này chưa trả chữ văn bản — vẫn ghi đúng mã DOC, đừng đổi sang loại khác cho «đạt».
- Không có tool nào trả mã cho một khẳng định → đó là điều bạn **không** biết từ SSB: nói rõ, đừng gắn căn cứ gần đúng.
- Người dùng muốn kiểm: lưu câu trả lời thành file `.md` rồi `python ssb.py cite-check <file hoặc thư mục>` — in % căn cứ đạt và lý do từng căn cứ không đạt. `calibrated: false` = con số chỉ để xem; lệnh không thấy khẳng định thiếu căn cứ.

## Ví dụ

- Khối căn cứ cuối câu «GĐ Ban TCNS duyệt bước B2 của QT_TCNS_01» (quy tắc 16):
  ```json
  {"can_cu": [
    {"loai": "VT", "ma": "VT008", "trich": "Giám đốc Ban Tổ chức - Nhân sự"},
    {"loai": "F3", "ma": "QT_TCNS_01|B2", "trich": "<tên bước B2 chép từ core.steps>"}
  ]}
  ```
