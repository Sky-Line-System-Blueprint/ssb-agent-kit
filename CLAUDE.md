# SSB Lookup (ssb_lookup) — Claude Code

Tên cũ `ssb-agent-kit` · repo public dùng chung cho tổ chức `Sky-Line-System-Blueprint` và các ban dùng vỏ `workspace`.

Repo này nối Claude Code với **SSB** qua MCP server `ssb` (`.mcp.json` → `ssb_mcp_bridge.py`), chỉ đọc — trừ sổ việc: ghi hai lượt, đưa bản xem trước cho người dùng, chỉ gọi lượt 2 khi người dùng đồng ý (SKILL quy tắc 17).

- Skill: `.claude/skills/ssb-lookup/SKILL.md` — dùng khi hỏi về chức danh (VT###), đơn vị (DV###), văn bản DOC, biểu mẫu BM, trách nhiệm của vị trí trong quy trình, trạng thái hệ thống.
- Không có MCP → `python ssb.py <lệnh>` (xem `python ssb.py -h`).
- Mã phải lấy từ tool, không đoán. Ambiguous → hỏi người dùng. Trả lời bằng tiếng Việt, ghi mã kèm tên.
- Câu trả lời có khẳng định về dữ liệu SSB → kết bằng khối ```json `{"can_cu": [{"loai", "ma", "trich"}]}` (trích nguyên văn từ kết quả tool — SKILL quy tắc 16); kiểm: `python ssb.py cite-check <file>`.
- Lỗi token → `python ssb.py setup` + `python ssb.py check` (token tại `~/.ssb/machine_token.txt`; không mở file token).
- Báo `không dùng token: …` (mã thoát 4) = máy này giới hạn thư mục được dùng token (`~/.ssb/allowed_roots`) → báo người dùng; không đổi thư mục, không sửa danh sách để chạy tiếp.
- Quyền nằm ở token: tool từ chối «chỉ dành cho …» khi `check` OK = token chưa có quyền tool đó → báo người dùng xin sysadmin, không thử đường khác.
