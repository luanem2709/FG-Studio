
# Góc máy theo nhịp truyện (tra bảng, đừng nghĩ lại từ đầu)

Nguồn kiến thức: `engine/freelancer-8/NGHIEN-CUU.md` (bài học từ OpenMontage — AGPL-3.0: chỉ dùng ý tưởng, không chép mã) và `engine/freelancer-8/DAO-DIEN.md` (shot list mẫu sinh từ dữ liệu).

| Nhịp | Cỡ cảnh | Góc / chuyển động | Vì sao |
|---|---|---|---|
| `hook` | rộng → trung (dolly-in chậm) | ngang tầm mắt, hơi cao | cho người xem thấy "thế giới có luật" rồi áp sát nhân vật |
| `world` | rộng, cắt nhanh 3–4 chi tiết | tĩnh hoặc pan chậm | mỗi câu một chi tiết cụ thể = một cú cắt |
| `stake` | cận (mặt/tay) | ngang tầm, tĩnh | gần gũi, cảm xúc cá nhân |
| `incident` | cận cực (vật/tay) → trung | đẩy nhanh vào | khoảnh khắc nhỏ gây hậu quả lớn |
| `clock` | trung ↔ cận, **cắt ngắn dần** | nghiêng nhẹ (dutch), rung rất nhẹ | căng thẳng tăng theo nhịp câu ngắn dần |
| `twist` | rộng bất ngờ (mở không gian) | kéo ra (dolly-out) / crane lên | "mở" thông tin mới = mở khung hình |
| `moral` | trung, hơi thấp | tĩnh | để câu nói lắng |
| `bookend` | rộng, lùi xa | kéo ra rất chậm | khép lại; lặp bố cục của `hook` để người xem nhận ra vòng tròn |

## Quy tắc cắt/dựng
- **Đường 180°:** giữ nhân vật chính cùng phía màn hình trong một cuộc hội thoại; khi đổi phải có cú cắt trung gian.
- **Eyeline:** ánh mắt nhân vật hướng về phía vật/người họ nhìn ở cú cắt kế tiếp.
- **Headroom:** chừa khoảng trống phía trên đầu ≈ 1/10 khung ở cảnh trung/cận.
- Mỗi shot có **lý do** (`why`) — không có lý do thì bỏ.
- Phụ đề: tối đa 2 dòng, ≤ 42 ký tự/dòng, chuyển đúng mốc câu (lấy từ `voice/timeline.json`).
- Letterbox 2.39:1 (1280×536 trong khung 1280×720) cho cảm giác điện ảnh.

## Dữ liệu
`shots.json`: mỗi shot có `id, scene, f:[từ,đến] (0..1 trong cảnh), size, angle, move, why, from, to?, lookFrom, lookTo?, fov?`. Mỗi cảnh phải được phủ kín từ 0 đến 1 bởi các shot liền nhau (bộ kiểm tra từ chối hở/chồng).
**Gọn:** đừng viết tay từng shot — sao chép shot list mẫu và chỉ sửa shot nào cần; preset theo nhịp ở bảng trên là điểm xuất phát.

## Giới hạn hiện tại
Engine hiện có **một mẫu cảnh** (`freelancer-8`, 8 cảnh dựng tay). Truyện kiểu "thị trấn" cần thư viện cảnh/đạo cụ mới — xem `docs/lo-trinh.md`.
