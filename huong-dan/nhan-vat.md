
# Nhân vật = dữ liệu, không phải lời mô tả

**Đọc trước:** `characters/_schema.md` (cấu trúc đầy đủ) và `characters/index.json` (mục lục ≈ 10 dòng — đủ để nhớ cả dàn nhân vật).

## Nguyên tắc gọn
- Mô tả nhân vật **một lần** trong `characters/<id>.json`. Mọi nơi khác chỉ viết `id` (vd. `"who": "bin"`).
- Không mở file chi tiết của nhân vật nếu chỉ cần biết họ là ai / giọng nào → `index.json` có sẵn.
- Nhân vật `khoa: true` là tài sản chốt: **không đổi** nếu người dùng không yêu cầu rõ.

## Thêm nhân vật mới (phỏng vấn ngắn, hỏi gộp một lần)
Hỏi 5 thứ: **tên · vai** (chinh/phu/dam-dong/ac) **· tuổi & kiểu** (plush hay blocky) **· 1–2 nét nhận diện** (màu, phụ kiện) **· giọng** (xem `voices/profiles.json`). Phần còn lại dùng mặc định.
Sau đó:
1. Ghi `characters/<id>.json` theo mẫu `bin.json`.
2. Thêm 1 dòng vào `characters/index.json`.
3. `node tools/check-bible.mjs` — phải xanh.
4. Dựng **một khung xem thử** (xem `dung-clip`, chế độ preview) để người dùng duyệt; ok thì đặt `"khoa": true`.

## Lấy hình mẫu từ avatar Roblox
Người dùng đưa link/ảnh avatar → ghi vào trường `nguon`, rút ra: màu da/áo/quần, kiểu tóc + màu tóc, phụ kiện (dùng từ vựng trong `_schema.md`; thiếu thì thêm một lần vào `engine/<mẫu>/scene.js`). Không tải/chép tài sản Roblox; chỉ dựng lại hình dáng từ khối cơ bản.

## Biến thể trang phục
Đặt trong `bien_the` (vd. `vest`), gọi bằng tên trong shot list. Không tạo nhân vật mới chỉ vì đổi áo.
