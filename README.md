# Clip Studio

Xưởng làm clip hoạt hình Roblox kể chuyện — tách rõ từng phần thành **hướng dẫn**, **dữ liệu** và **công cụ**, để làm clip nhanh và gọn.

```
formulas/    công thức kể chuyện (học từ @tuilabin1)      
characters/  character bible (nhớ nhân vật bằng id)        
voices/      hồ sơ giọng + từ điển phát âm                  
engine/      dựng clip (three.js + Chrome + ffmpeg)        
tools/       script-lint · check-bible · voice.py           
projects/    mỗi clip một thư mục
huong-dan/   5 quy trình (viet-kich-ban, nhan-vat, giong-doc, goc-may, dung-clip)
docs/        lo-trinh.md (giới hạn + việc kế tiếp)
```

## Bắt đầu nhanh
```powershell
npm install
npm test                                                   # lint + bible
node tools/script-lint.mjs projects/mau-giong-noi/script.json
python tools/voice.py projects/mau-giong-noi               # chỉ tính; thêm --yes để thật sự gửi lời đọc đi tổng hợp
python tools/voice.py --test "Ở thị trấn này, ai nói dối sẽ mất tiếng nói." --presets ke-chuyen-tram,ke-chuyen-nu --yes
```

## Trạng thái thật
Xem [`docs/lo-trinh.md`](docs/lo-trinh.md): công thức, bible, giọng và engine mẫu `freelancer-8` chạy được; **cầu nối từ kịch bản mới sang engine và thư viện cảnh theo dữ liệu chưa làm**.

Nguồn cảm hứng: kênh Tôi Là Bin (chỉ học cấu trúc), OpenMontage (AGPL-3.0, chỉ học ý tưởng).
