# Lộ trình & giới hạn hiện tại (nói thẳng)

## Đã có và chạy được
- Công thức kể chuyện đo từ kênh mẫu + bộ lint cấu trúc (`tools/script-lint.mjs`, có test).
- Character bible (schema, 5 nhân vật, bộ kiểm `tools/check-bible.mjs`, có test).
- Giọng đọc theo câu có nhịp/khoảng lặng/cache (`tools/voice.py`) + hồ sơ giọng + từ điển phát âm.
- Dựng video dọc từ ảnh tĩnh (`tools/dung-anh.py`): phân cảnh `canh.json`, zoom punch-in, phụ đề giữa màn hình, SFX; chạy cho "Luật kỳ quặc".
- Engine dựng clip `freelancer-8` (three.js + Chrome + ffmpeg): xem thử ảnh và video đầy đủ.
- 5 hướng dẫn quy trình riêng: `viet-kich-ban`, `nhan-vat`, `giong-doc`, `goc-may`, `dung-clip` (thư mục `huong-dan/`).

## Chưa có (việc kế tiếp, theo thứ tự đáng làm)
1. **Cầu nối `script.json` → engine.** Engine hiện dựng 8 cảnh *cố định* của truyện freelancer và đọc `loi-doc.json` 10 câu. Truyện mới (kiểu thị trấn) chưa dựng được hình từ `script.json`.
2. **Thư viện cảnh/đạo cụ theo dữ liệu**: địa điểm (thị trấn, phòng, tường/cổng, giếng…), đạo cụ (băng chuyền, tượng, đồng hồ…) khai báo bằng JSON để không phải sửa mã cho mỗi truyện. Đây là phần tốn công nhất nhưng là chìa khoá "thay một studio".
3. **Preset góc máy theo nhịp thành mã** (hiện là bảng tra trong skill `goc-may`).
4. **Giọng chất lượng cao hơn** nếu edge-tts chưa đủ lôi cuốn (giọng cục bộ hoặc dịch vụ trả phí).
5. Phụ đề từ `voice/timeline.json` và xuất clip dọc 9:16 cho Shorts.
