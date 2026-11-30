
# Viết kịch bản

**Đọc trước:** `formulas/cong-thuc-bin.md` (khung 8 nhịp) và `characters/index.json` (chỉ mục nhân vật — KHÔNG mở file chi tiết nếu không cần).

## Quy trình 
1. **Đề xuất 3 luật thế giới** — mỗi luật một dòng: `Ở <nơi> này, <điều kiện đời thường> thì <hậu quả nặng>.` Hỏi người dùng chọn 1 (≈100 token, rẻ hơn viết 3 kịch bản).
2. Với luật được chọn, **viết một lần** `projects/<tên>/script.json` (≈350 từ):
   ```json
   { "title": "...", "giong": "ke-chuyen-nu", "beats": [ { "k": "hook", "text": "..." }, { "k": "stake", "who": "bin", "text": "..." } ] }
   ```
   Đủ 8 nhịp theo thứ tự: `hook, world, stake, incident, clock, twist, moral, bookend`. `who` là **id nhân vật** (không mô tả lại ngoại hình).
3. **Chạy `node tools/script-lint.mjs projects/<tên>/script.json`**. Sửa đúng chỗ lint báo — **đừng viết lại cả kịch bản**; chỉ sửa beat lỗi bằng Edit.
4. Chốt xong mới sang `giong-doc`.

## Quy tắc viết
- Câu đầu = luật + hậu quả, không chào hỏi. Câu cụt (10–14 từ), từ cụ thể, không "rất/vô cùng/cực kỳ".
- Gieo ở `world`/`stake` thì phải gặt ở `twist`/`bookend`. `bookend` lặp lại hook với nghĩa mới (lint kiểm ≥ 3 từ khoá chung).
- Người kể ngôi thứ nhất; nhân vật chính trẻ em thường hợp (giọng ngây thơ vs luật tàn nhẫn).
- **Truyện phải gốc.** Chỉ học cấu trúc/nhịp của kênh mẫu, không chép cốt truyện hay câu chữ.
- Độ dài 1300–2100 ký tự (≈ 2–3 phút ở tốc độ đọc 11–12 ký tự/giây).
