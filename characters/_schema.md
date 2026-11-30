# Character bible — cấu trúc nhân vật (đọc file này trước khi tạo/sửa nhân vật)

**Nguyên tắc gọn:** nhân vật chỉ được mô tả **một lần**, trong `characters/<id>.json`. Kịch bản, shot list, lệnh dựng… chỉ nhắc **`id`** (vd. `"who": "bin"`). Không bao giờ mô tả lại ngoại hình trong lời nhắc/kịch bản. Chỉ cần đọc `index.json` (≈ 10 dòng) để nhớ cả dàn nhân vật; chỉ mở file chi tiết khi cần sửa.

## Cấu trúc một nhân vật

```jsonc
{
  "id": "bin",                       // a-z0-9-, duy nhất, dùng khắp nơi
  "ten": "Bin",                      // tên hiển thị / tên người kể gọi
  "vai": "nguoi-ke | chinh | phu | dam-dong | ac",   // vai trong truyện
  "tuoi": 12,                        // ảnh hưởng chọn giọng + tỉ lệ cơ thể
  "kieu": "plush | blocky",          // plush = tròn mềm (avatar người dùng); blocky = Roblox R6 khối
  "dang": {                          // NGOẠI HÌNH — màu #RRGGBB, giá trị rời rạc, engine đọc trực tiếp
    "da": "#f3f6fa", "ao": "#17171c", "tay_ao": "#17171c", "quan": "#17171c", "giay": "#ffffff",
    "toc": "short|long|bun|cap|messy", "mau_toc": "#101014",
    "phu_kien": ["vuong-mien-xanh", "canh-xam", "tim-bay"]   // từ vựng phụ kiện: xem bên dưới
  },
  "bien_the": { "vest": { "ao": "#2b2f3a", "ghi_chu": "đổi vai, cùng một người" } },  // trang phục thay thế, gọi bằng tên
  "mat": { "binh_thuong": "flat", "vui": "smile", "buon": "sad", "soc": "shock", "met": "tired", "nhech": "smirk" },  // cảm xúc → kiểu mặt
  "giong": "ke-chuyen-nu",           // id trong voices/profiles.json
  "tinh_cach": ["ngay-tho", "can-trong"],   // 2–4 thẻ, để viết thoại đúng chất
  "cach_noi": "câu cụt, hay hỏi lại",       // 1 dòng
  "cau_cua_mieng": null,             // tuỳ chọn
  "quan_he": { "me": "me-bin" },     // id → mô tả ngắn ("con", "bạn thân", "kẻ thù")
  "nguon": "avatar Roblox của người dùng (id 175667930)"   // lấy hình mẫu ở đâu
}
```

## Từ vựng phụ kiện (`phu_kien`) — engine hiểu sẵn
`vuong-mien-xanh`, `canh-xam`, `tim-bay`, `ba-lo` (kèm màu), `mu-bao-hiem`, `ao-phao`, `khau-trang`, `kinh`, `bang-ca-nhan`, `co-do`.
Muốn thêm phụ kiện mới → thêm vào đây **và** vào `engine/<mẫu>/scene.js` (một lần), rồi mọi nhân vật dùng lại được.

## Quy trình thêm nhân vật mới (xem huong-dan/nhan-vat)
1. Hỏi người dùng 5 thứ: tên · vai · tuổi/kiểu · 1–2 nét nhận diện (màu/phụ kiện) · giọng.
2. Điền JSON theo mẫu (dùng giá trị mặc định cho phần không nói), lưu `characters/<id>.json`.
3. Thêm một dòng vào `characters/index.json`.
4. Chạy `node tools/check-bible.mjs` (kiểm schema, id trùng, giọng tồn tại, màu hợp lệ).
5. Dựng **ảnh xem thử một khung** (không dựng cả clip) để người dùng duyệt ngoại hình; **chốt rồi thì khoá** (`"khoa": true`) — sau đó không đổi trừ khi người dùng yêu cầu.

## Vì sao có `khoa`
Nhân vật là tài sản lặp lại ở mọi clip. Khoá = đảm bảo cùng một nhân vật nhìn như nhau ở clip 1 và clip 50 mà không phải mô tả lại.
