
# Giọng đọc

Giọng "lôi cuốn" của kể chuyện kiểu Bin đến từ **nhịp**, không phải từ giọng đắt tiền: chậm (≈ 11–12 ký tự/giây), câu cụt, **khoảng lặng có chủ đích**, hạ giọng ở câu hook/moral/bookend, dồn nhẹ ở nhịp `clock`.

## Cấu hình (dữ liệu)
- `voices/profiles.json` — hồ sơ: `voice`, `rate`, `pitch`, `volume`, `pause` (ms sau từng dấu câu), `beat` (ms thêm khi hết một nhịp), `nhip` (ghi đè rate/pitch theo nhịp). Nhân vật tham chiếu giọng bằng id hồ sơ.
- `voices/lexicon.json` — sửa phát âm (Roblox → Rô-blốc, số → chữ). Chỉ ảnh hưởng giọng, không ảnh hưởng phụ đề. Nghe thấy đọc sai → thêm một dòng.

## Chạy
```powershell
python tools/voice.py projects/<tên>            # CHỈ TÍNH: bao nhiêu câu mới, bao nhiêu ký tự sẽ gửi (không gửi gì)
python tools/voice.py projects/<tên> --yes      # sau khi người dùng đồng ý gửi
python tools/voice.py --test "Câu thử." --presets ke-chuyen-tram,ke-chuyen-nu --yes   # nghe thử → voice-test/*.mp3
python tools/voice.py --test "Câu thử." --presets ke-chuyen-nu --rate=-16% --pitch=-5Hz --yes   # tinh chỉnh
```
Kết quả: `projects/<tên>/voice/narration.wav` + `timeline.json` (mốc bắt đầu từng câu → phụ đề và độ dài cảnh).

## Bảo mật (bắt buộc)
edge-tts là dịch vụ online của **Microsoft: lời đọc bị gửi ra ngoài**. **Luôn chạy bản "chỉ tính" trước, nói rõ số ký tự, và chỉ thêm `--yes` khi người dùng đồng ý.** Không đưa lời đọc có thông tin cá nhân/khoá bí mật.

## Tiết kiệm
- Cache theo từng câu (hash văn bản + giọng + tốc độ): sửa 1 câu chỉ tổng hợp lại đúng câu đó, câu cũ không gửi lại.
- Chỉnh nhịp bằng `pause`/`nhip` trong JSON rồi chạy lại: **các câu không đổi giọng thì dùng cache**, chỉ ghép lại khoảng lặng (không gọi dịch vụ nếu rate/pitch không đổi).
- Chọn giọng bằng tai: tạo 2–3 mẫu `--test`, để người dùng nghe rồi chốt `default`. Đừng tranh luận giọng bằng chữ.

## Các lựa chọn khác (chưa tích hợp)
