
# Dựng clip

Engine: `engine/<mẫu>/` (hiện: `freelancer-8`). Kết xuất là mã: three.js trong Chrome (playwright-core) → ảnh từng khung → ffmpeg. **Không gọi mô hình lúc dựng.**

## Cần có
Chrome hoặc Edge · `ffmpeg` trong PATH · `npm install` (playwright-core) · Python + `pip install edge-tts` (chỉ khi làm giọng).

## Thứ tự (kiểm rẻ trước, dựng đắt sau)
```powershell
node tools/check-bible.mjs                                   # nhân vật + giọng hợp lệ
node tools/script-lint.mjs projects/<tên>/script.json        # cấu trúc kịch bản
python tools/voice.py projects/<tên> --yes                   # giọng (chỉ khi đã được đồng ý gửi lời đọc)
node engine/freelancer-8/timing.mjs --project projects/<tên> # timeline từ giọng
node engine/freelancer-8/mix.mjs --project projects/<tên>    # trộn giọng + nền + tiếng đệm
node engine/freelancer-8/render.mjs --project projects/<tên> --preview   # ẢNH xem thử, vài giây
node engine/freelancer-8/render.mjs --project projects/<tên>             # video đầy đủ (~1 phút)
```
**Luôn `--preview` trước** (mỗi cảnh một ảnh, ~3 giây): duyệt bố cục/nhân vật bằng ảnh rồi mới dựng video. Dựng lại video chỉ khi dữ liệu đổi.

## Lưu ý
- Engine đọc `characters.json`, `shots.json`, `timing.json` trong thư mục dự án; `loi-doc.json` là định dạng cũ của mẫu `freelancer-8` (10 câu). Cầu nối từ `script.json` (8 nhịp) sang engine **chưa làm** — xem `docs/lo-trinh.md`. Hiện chạy trọn vẹn: mẫu `freelancer-8` với dữ liệu trong `engine/freelancer-8/`.
- Xem ảnh `preview/*.jpg` trực tiếp để duyệt.
