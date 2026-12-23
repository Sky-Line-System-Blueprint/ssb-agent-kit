# Mô hình tổ chức

Đọc trước khi trả lời về cây đơn vị, vị trí, tuyến báo cáo, chức danh theo nhiệm vụ, chức năng nhiệm vụ hoặc ý nghĩa một trường dữ liệu.

## Tool

| Cần | MCP tool | CLI tương đương |
|---|---|---|
| Ý nghĩa các trường (kind, status, owner_unit, legacy_doc_no…) | `get_schema` | `python ssb.py get /api/v1/schema` |
| Cây tổ chức đầy đủ (lớn) — đơn vị thuộc đâu, vị trí ở đơn vị nào, ai báo cáo ai | `get_org_live` | `python ssb.py get /api/v1/org-live` |
| Bảng org phẳng (units, roles, ranks, sites, positions, position_relations, schools, duty_titles) | `get_org_tables {tables?}` | `python ssb.py get "/api/v1/org-tables?tables=positions"` |
| **Chức năng nhiệm vụ** của một ban/cơ sở: chức năng (F0) → nhiệm vụ chính (F1) → nhiệm vụ chi tiết (F2, kèm tần suất + kết quả đầu ra) | `get_functions {owner_unit?, level?}` | `python ssb.py functions DV12 [--level f2]` |

## Mô hình tổ chức

- **Đơn vị** `DV###`. Cây nhiều gốc: đơn vị cấp `governance`/`top`/`high` (HĐQT, BTGĐ, các ban, cơ sở…) chưa khai trực thuộc là gốc riêng (không còn gốc chung `DV00`). Đơn vị có ở mỗi cơ sở thì có bản mẫu `DV###` và bản theo cơ sở `DV###|CS#` (tên, cấp, loại lấy theo bản mẫu).
- **Chức năng nhiệm vụ** (SSB ADR-086): `get_functions` trả `{f0, f1, f2}`. F0 có `owner_unit` (ban hoặc `DV20` = bộ chung cho mọi cơ sở); F1 trỏ cha bằng `f0_id`, F2 bằng `f1_id`; thứ tự theo `ord`. Lọc `owner_unit` = F0 của đơn vị đó + F1/F2 con. Chưa có liên kết F2 → quy trình F3 (chưa gán) và chưa có RACI theo F2 — đừng suy ra ai làm nhiệm vụ nào từ catalog này.
- **Vị trí mẫu** `VT###` (tên vị trí, cấp bậc). **Vị trí** = vị trí mẫu đặt trong một đơn vị ở một nơi làm việc: `VT###` hoặc `VT###|CS#`. Các tool `f3_*` nhận vị trí mẫu (`VT###`, bỏ hậu tố `|CS#`).
- **Chức danh theo nhiệm vụ** `CD###` (SSB ADR-098) giao cho người đang giữ vị trí, không phải vị trí trong cây đơn vị: cấp trường (`CD###|HP###` — Hiệu trưởng, GVCN…), cấp cơ sở (`CD###|CS#`) hoặc cấp công ty (`CD###`). Trường `HP###` gắn cơ sở qua `sites.preschool_id` / `k12school_id`.
- **Trực thuộc** (`belongs_to`, lưu) khác **chịu điều hành** (`manager_unit`, dẫn xuất): một ban là gốc riêng (không trực thuộc ai) nhưng do Tổng Giám đốc điều hành. Tuyến điều hành không lưu riêng mà suy ra từ cấp trên trực tiếp của người đứng đầu đơn vị (`owner`).
- **Một mã `VT###` hai nghĩa**: trong bảng `roles` là vị trí mẫu; trong bảng `positions` là vị trí khối văn phòng của vị trí mẫu đó (`VT###|CS#` = vị trí ở cơ sở). Xem `get_schema` → `conventions`.
- **Quan hệ giữa vị trí** (`position_relations.kind`): `reports_to` (cấp trên trực tiếp, mỗi vị trí một) · `professional` (chỉ đạo chuyên môn) · `serves` (phục vụ / hỗ trợ, vd. nhân viên IT phục vụ GĐ cơ sở) · `outsource_managed_by` (đơn vị thuê ngoài do vị trí nào quản lý).
- `get_org_live` là **cây cấu trúc** (SSB ADR-079): mỗi đơn vị có `parent` (cha trong cây trực thuộc — luật `tree_parent`, KHÔNG phải tuyến điều hành), `belongs_to`, `manager_unit` (chịu điều hành), `owner`, `site_id`, `template_id`, `is_template`; mỗi **vị trí** nằm ở đúng đơn vị của nó, có `site_id`, `reports_to`, `professional[]`, `serves[]`, `outsource_managed_by`. Lát `organization_cs` = đơn vị mẫu + bản cơ sở; gốc của một lát có thể có `parent` ở lát khác. Sơ đồ theo tuyến điều hành chỉ có trên giao diện SSB (tab Sơ đồ). Nhánh `school_system` (ADR-098 bước 4): `sites[]` → `schools[]` (mầm non trước, phổ thông sau) → `duty_titles` dạng cây theo `reports_to` (con ở `subordinates`), kèm `duty_titles` cấp cơ sở và `company.duty_titles` cấp công ty.

## Ví dụ

- «Ban Tổ chức - Nhân sự có những chức năng gì?» → `resolve_owner {label: "Ban Tổ chức - Nhân sự"}` → DV12 → `get_functions {owner_unit: "DV12"}` → liệt kê F0, dưới mỗi F0 là F1 (theo `ord`); chỉ đi xuống F2 khi người dùng hỏi chi tiết.
