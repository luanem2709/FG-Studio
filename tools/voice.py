"""Tổng hợp giọng đọc theo TỪNG CÂU bằng edge-tts, ghép có khoảng lặng theo dấu câu/nhịp (kể chuyện kiểu Bin).

  python tools/voice.py projects/<tên>                 # chỉ báo: bao nhiêu ký tự sẽ gửi, bao nhiêu câu đã có trong cache (KHÔNG gửi gì)
  python tools/voice.py projects/<tên> --yes           # đồng ý gửi lời đọc tới dịch vụ giọng online của Microsoft rồi tổng hợp
  python tools/voice.py --test "Câu thử." --presets ke-chuyen-tram,ke-chuyen-nu --yes    # nghe thử nhiều hồ sơ giọng → voice-test/*.mp3

Đầu vào : <dự án>/script.json (beats[].k, .text, .who?) + voices/profiles.json + voices/lexicon.json
Đầu ra  : <dự án>/voice/narration.wav + <dự án>/voice/timeline.json (mốc bắt đầu từng câu → phụ đề/cảnh) ; cache theo nội dung nên
          sửa một câu chỉ tổng hợp lại đúng câu đó (tiết kiệm thời gian, không gửi lại những câu không đổi).
Bảo mật : văn bản bị GỬI RA ngoài (Microsoft) nên cần cờ --yes; không có cờ thì chỉ tính toán.
"""
import argparse
import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
import wave

for _s in (sys.stdout, sys.stderr):  # Windows mặc định cp1252 → lỗi khi in tiếng Việt
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SENT = re.compile(r"(?<=[.!?…])\s+")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def apply_lexicon(text, lex):
    """Thay từ khoá nguyên từ (không phân biệt hoa/thường) — chỉ dành cho giọng, không đụng phụ đề."""
    items = {k.lower(): v for k, v in lex.items() if not k.startswith("_")}

    def rep(m):
        return items.get(m.group(0).lower(), m.group(0))

    if not items:
        return text
    pattern = r"(?<![\w])(" + "|".join(sorted((re.escape(k) for k in items), key=len, reverse=True)) + r")(?![\w])"
    return re.sub(pattern, rep, text, flags=re.IGNORECASE)


def merged(profile, kind):
    p = {k: profile[k] for k in ("voice", "rate", "pitch", "volume")}
    p.update(profile.get("nhip", {}).get(kind, {}))
    return p


def digest(p, text):
    return hashlib.sha1(f"{p['voice']}|{p['rate']}|{p['pitch']}|{p['volume']}|{text}".encode("utf-8")).hexdigest()[:16]


def pause_ms(profile, sentence, last_in_beat, kind):
    end = sentence.rstrip()[-1:]
    ms = profile["pause"].get(end, profile["pause"].get(".", 450))
    if last_in_beat:
        ms = max(ms, profile.get("beat", {}).get(kind, 0))
    return ms


async def synth(text, p, out_mp3, _nested=False):
    import edge_tts

    last = "?"
    for attempt in range(1, 13):
        # dịch vụ đôi khi từ chối câu ngắn kết thúc bằng dấu chấm (NoAudioReceived): sau 4 lần thì bỏ dấu chấm cuối (khoảng lặng vẫn theo dấu câu gốc)
        say = text if attempt <= 4 else text.rstrip().rstrip(".")
        try:
            data = bytearray()

            async def pull():
                async for chunk in edge_tts.Communicate(say, p["voice"], rate=p["rate"], pitch=p["pitch"], volume=p["volume"]).stream():
                    if chunk["type"] == "audio":
                        data.extend(chunk["data"])

            await asyncio.wait_for(pull(), timeout=25)
            if data:
                with open(out_mp3, "wb") as f:
                    f.write(data)
                return True
        except Exception as e:  # noqa: BLE001
            last = type(e).__name__
        await asyncio.sleep(1.2)
    # dịch vụ đôi khi từ chối đúng một câu (NoAudioReceived, phụ thuộc văn bản): thử cắt tại dấu phẩy rồi nối hai nửa
    parts = [x.strip() for x in re.split(r"(?<=,)\s+", text) if x.strip()]
    if len(parts) > 1 and not _nested:
        mid = len(parts) // 2
        halves = [" ".join(parts[:mid]), " ".join(parts[mid:])]
        blobs = []
        for h in halves:
            tmp = out_mp3 + ".part"
            if not await synth(h, p, tmp, _nested=True):
                return False
            with open(tmp, "rb") as f:
                blobs.append(f.read())
            os.remove(tmp)
        with open(out_mp3, "wb") as f:
            f.write(b"".join(blobs))
        return True
    print(f"  THẤT BẠI ({last}): {text[:50]}", flush=True)
    return False


def to_wav(mp3, wav):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ar", "24000", "-ac", "1", "-sample_fmt", "s16", wav], capture_output=True)
    return r.returncode == 0


def wav_info(path):
    with wave.open(path, "rb") as w:
        return w.getnframes(), w.getframerate()


def build_items(script, profiles, lexicon, default_profile):
    prof = profiles["profiles"][script.get("giong") or default_profile]
    items = []
    for bi, b in enumerate(script["beats"]):
        sents = [s.strip() for s in SENT.split(b["text"].strip()) if s.strip()]
        p = merged(prof, b["k"])
        for si, s in enumerate(sents):
            items.append({"beat": bi, "k": b["k"], "who": b.get("who"), "text": s, "say": apply_lexicon(s, lexicon), "p": p, "pause": pause_ms(prof, s, si == len(sents) - 1, b["k"])})
    return prof, items


async def run_project(project, yes):
    profiles = load(os.path.join(ROOT, "voices", "profiles.json"))
    lexicon = load(os.path.join(ROOT, "voices", "lexicon.json"))
    script = load(os.path.join(project, "script.json"))
    prof, items = build_items(script, profiles, lexicon, profiles["default"])
    vdir = os.path.join(project, "voice", "cache")
    os.makedirs(vdir, exist_ok=True)
    todo = [it for it in items if not os.path.exists(os.path.join(vdir, digest(it["p"], it["say"]) + ".wav"))]
    chars = sum(len(it["say"]) for it in todo)
    print(f"{len(items)} câu; {len(items) - len(todo)} đã có trong cache; {len(todo)} câu mới ({chars} ký tự) sẽ GỬI tới dịch vụ giọng online của Microsoft.")
    if todo and not yes:
        print("Chưa gửi gì. Chạy lại với --yes nếu đồng ý.")
        return 3
    for i, it in enumerate(todo, 1):
        h = digest(it["p"], it["say"])
        mp3 = os.path.join(vdir, h + ".mp3")
        if not await synth(it["say"], it["p"], mp3) or not to_wav(mp3, os.path.join(vdir, h + ".wav")):
            return 1
        print(f"  [{i}/{len(todo)}] {it['k']}: {it['text'][:48]}", flush=True)
    # ghép
    out_wav = os.path.join(project, "voice", "narration.wav")
    timeline, t = [], 0.0
    with wave.open(out_wav, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        for it in items:
            h = digest(it["p"], it["say"])
            with wave.open(os.path.join(vdir, h + ".wav"), "rb") as w:
                frames = w.readframes(w.getnframes())
                dur = w.getnframes() / w.getframerate()
            out.writeframes(frames)
            silence = int(24000 * it["pause"] / 1000)
            out.writeframes(b"\x00\x00" * silence)
            timeline.append({"beat": it["beat"], "k": it["k"], "who": it["who"], "text": it["text"], "start": round(t, 3), "dur": round(dur, 3), "pause": it["pause"]})
            t += dur + it["pause"] / 1000
    with open(os.path.join(project, "voice", "timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"voice": prof["voice"], "total": round(t, 3), "sentences": timeline}, f, ensure_ascii=False, indent=1)
    print(f"✓ narration.wav {t:.1f}s, {len(timeline)} câu → {os.path.join(project, 'voice')}")
    return 0


async def run_test(text, presets, yes, rate, pitch):
    profiles = load(os.path.join(ROOT, "voices", "profiles.json"))
    lexicon = load(os.path.join(ROOT, "voices", "lexicon.json"))
    say = apply_lexicon(text, lexicon)
    print(f"Thử {len(presets)} hồ sơ giọng với {len(say)} ký tự — sẽ GỬI tới dịch vụ giọng online của Microsoft.")
    if not yes:
        print("Chưa gửi gì. Chạy lại với --yes nếu đồng ý.")
        return 3
    out_dir = os.path.join(ROOT, "voice-test")
    os.makedirs(out_dir, exist_ok=True)
    for name in presets:
        p = merged(profiles["profiles"][name], "hook")
        if rate:
            p["rate"] = rate
        if pitch:
            p["pitch"] = pitch
        out = os.path.join(out_dir, f"{name}{'_' + rate if rate else ''}{'_' + pitch if pitch else ''}.mp3".replace("%", "p"))
        ok = await synth(say, p, out)
        print(("  ✓ " if ok else "  ✗ ") + out)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?")
    ap.add_argument("--yes", action="store_true", help="đồng ý gửi lời đọc ra dịch vụ giọng online")
    ap.add_argument("--test")
    ap.add_argument("--presets", default="ke-chuyen-tram,ke-chuyen-nu")
    ap.add_argument("--rate")
    ap.add_argument("--pitch")
    a = ap.parse_args()
    if a.test:
        sys.exit(asyncio.run(run_test(a.test, a.presets.split(","), a.yes, a.rate, a.pitch)))
    if not a.project:
        ap.error("cần thư mục dự án hoặc --test")
    sys.exit(asyncio.run(run_project(os.path.abspath(a.project), a.yes)))


if __name__ == "__main__":
    main()
