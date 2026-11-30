"""Dựng video dọc 9:16 từ ẢNH TĨNH + lời đọc: zoom punch-in theo câu, phụ đề giữa màn hình, chữ lớn đầu hồi, SFX tổng hợp.

  python tools/dung-anh.py projects/<tên>                 # video đầy đủ → <dự án>/out/<tên>.mp4
  python tools/dung-anh.py projects/<tên> --preview       # chỉ 1 ảnh mỗi cảnh → <dự án>/out/preview/ (vài giây)

Đầu vào : <dự án>/script.json (beats → các hồi), <dự án>/canh.json (phân cảnh), <dự án>/hinh/*.png,
          <dự án>/giong-noi/audio/cNN.mp3|wav|m4a (giọng bạn tự tạo, đặt theo mã câu c01…; thiếu thì ước lượng thời lượng theo chữ và video chạy KHÔNG có giọng)
Đầu ra  : mp4 H.264 + AAC 1080x1920 30 fps, <dự án>/out/timeline.json (mốc từng câu/cảnh)
Không gửi gì ra ngoài: chạy hoàn toàn trên máy (Pillow + numpy + ffmpeg).
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FONT = os.path.join(ROOT, "assets", "fonts", "BeVietnamPro-ExtraBold.ttf")
W, H = 1080, 1920
CPS = 11.5
GAP = 0.28  # nghỉ sau mỗi câu (giây)
HOI_GAP = 0.35  # nghỉ thêm khi hết hồi
LEAD = 0.3
TAIL = 0.9
YELLOW = (255, 214, 64)
WHITE = (255, 255, 255)


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def build_timeline(script, project):
    """Danh sách câu (id, hồi, chữ, bắt đầu, thời lượng, file giọng) theo thứ tự đọc."""
    sents, n, t = [], 0, LEAD
    audio_dir = os.path.join(project, "giong-noi", "audio")
    for hi, b in enumerate(script["beats"], 1):
        parts = [s for s in re.split(r"(?<=[.!?…])\s+", b["text"].strip()) if s]
        for ci, s in enumerate(parts, 1):
            n += 1
            sid = f"c{n:02d}"
            f = next(iter(glob.glob(os.path.join(audio_dir, sid + ".*"))), None)
            d = probe(f) if f else None
            real = d is not None
            if not real:
                d = max(1.2, len(s) / CPS)
            sents.append({"id": sid, "hoi": hi, "cau": ci, "text": s, "start": t, "dur": d, "file": f if real else None})
            t += d + GAP
        t += HOI_GAP
    return sents, t + TAIL - GAP - HOI_GAP


def build_shots(canh, sents, total):
    shots = []
    for sh in canh["shots"]:
        ss = [s for s in sents if s["hoi"] == sh["hoi"] and sh["cau"][0] <= s["cau"] <= sh["cau"][1]]
        if not ss:
            raise SystemExit(f"cảnh hồi {sh['hoi']} cau {sh['cau']}: không có câu nào")
        shots.append({**sh, "start": ss[0]["start"], "sents": ss})
    shots.sort(key=lambda s: s["start"])
    shots[0]["start"] = 0.0
    for i, s in enumerate(shots):
        s["end"] = shots[i + 1]["start"] if i + 1 < len(shots) else total
    # mỗi câu phải thuộc đúng một cảnh
    covered = sorted(x["id"] for s in shots for x in s["sents"])
    missing = [x["id"] for x in sents if x["id"] not in covered]
    if missing or len(covered) != len(set(covered)):
        raise SystemExit(f"canh.json không phủ đúng mỗi câu một lần (thiếu: {missing[:6]})")
    return shots


def font(size):
    return ImageFont.truetype(FONT, size)


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_layer(text, size, fill, width=900, stroke=10, line_gap=1.12):
    fnt = font(size)
    probe_img = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines = wrap(probe_img, text, fnt, width)
    lh = int(size * line_gap)
    img = Image.new("RGBA", (width + 2 * stroke + 20, lh * len(lines) + 2 * stroke + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=fnt)
        x = (img.width - tw) / 2
        y = stroke + 5 + i * lh
        d.text((x, y), ln, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return img


class Plate:
    """Một ảnh nguồn đã cắt vùng + dữ liệu để dựng khung theo zoom."""

    def __init__(self, project, sh):
        im = Image.open(os.path.join(project, "hinh", sh["anh"])).convert("RGB")
        x0, y0, x1, y1 = sh["vung"]
        self.reg = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        self.mode = sh.get("mode", "cover")
        self.tam = sh.get("tam", [0.5, 0.5])
        if self.mode == "fit":
            bg = self.cover_window(1.0, (0.5, 0.5))
            self.bg = self.reg.resize((W, H), Image.BILINEAR, box=bg).filter(ImageFilter.GaussianBlur(28))
            self.bg = Image.eval(self.bg, lambda v: int(v * 0.55))

    def cover_window(self, z, tam):
        rw, rh = self.reg.size
        if rw / rh > W / H:
            hb, wb = rh, rh * W / H
        else:
            wb, hb = rw, rw * H / W
        w, h = wb / z, hb / z
        cx, cy = tam[0] * rw, tam[1] * rh
        l = min(max(cx - w / 2, 0), rw - w)
        t = min(max(cy - h / 2, 0), rh - h)
        return (l, t, l + w, t + h)

    def frame(self, z):
        if self.mode == "cover":
            return self.reg.resize((W, H), Image.BILINEAR, box=self.cover_window(z, self.tam))
        rw, rh = self.reg.size
        w, h = rw / z, rh / z
        l = min(max(self.tam[0] * rw - w / 2, 0), rw - w)
        t = min(max(self.tam[1] * rh - h / 2, 0), rh - h)
        fh = max(1, round(h * W / w))
        fg = self.reg.resize((W, fh), Image.BILINEAR, box=(l, t, l + w, t + h))
        out = self.bg.copy()
        out.paste(fg, (0, (H - fh) // 2))
        return out


def ease(u):
    return 1 - (1 - u) ** 2


def render_state(shots, plates, sents, layers, t):
    sh = next((s for s in shots if s["start"] <= t < s["end"]), shots[-1])
    idx = shots.index(sh)
    u = (t - sh["start"]) / max(0.001, sh["end"] - sh["start"])
    z0, z1 = sh.get("zoom", [1.0, 1.15])
    z = z0 + (z1 - z0) * ease(min(1.0, max(0.0, u)))
    cur = next((s for s in sh["sents"] if s["start"] - 0.05 <= t < s["start"] + s["dur"] + GAP), None)
    if cur:
        dt = t - cur["start"]
        if 0 <= dt < 0.25:
            z *= 1 + 0.06 * (1 - dt / 0.25) ** 2  # punch-in mỗi câu
    img = plates[idx].frame(z)
    if "chu" in sh and u < 1.0 and layers["chu"].get(idx):
        lay = layers["chu"][idx]
        img.paste(lay, ((W - lay.width) // 2, 230), lay)
    if cur:
        lay = layers["sub"][cur["id"]]
        dt = max(0.0, t - cur["start"])
        if dt < 0.14:  # hiện bật ra
            k = 0.85 + 0.15 * (dt / 0.14)
            lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
        img.paste(lay, ((W - lay.width) // 2, 1180 - lay.height // 2), lay)
    return img


def make_layers(shots, sents):
    layers = {"sub": {}, "chu": {}}
    first = {}
    for s in sents:
        first.setdefault(s["hoi"], s["id"])
    for s in sents:
        fill = YELLOW if first[s["hoi"]] == s["id"] else WHITE
        layers["sub"][s["id"]] = text_layer(s["text"], 66, fill)
    for i, sh in enumerate(shots):
        if sh.get("chu"):
            layers["chu"][i] = text_layer(sh["chu"], 92, YELLOW, width=940, stroke=12, line_gap=1.08)
    return layers


def sfx_inputs(canh, shots):
    """Trả về [(thời điểm, biểu thức lavfi, độ dài)] cho tiếng hiệu ứng."""
    ev = []
    expr = {
        "boom": ("aevalsrc='0.9*sin(2*PI*(70-30*t)*t)*exp(-6*t)':s=44100:d=0.7", 0.7),
        "whoosh": ("anoisesrc=d=0.4:c=pink:a=0.5,highpass=f=500,lowpass=f=4500,afade=t=in:d=0.12,afade=t=out:st=0.18:d=0.22,volume=0.9", 0.4),
        "ding": ("aevalsrc='0.35*sin(2*PI*1320*t)*exp(-5*t)':s=44100:d=0.9", 0.9),
        "scratch": ("aevalsrc='0.5*sin(2*PI*(1800*t-4200*t*t))*(1-t/0.35)':s=44100:d=0.35", 0.35),
    }
    first_of = {}
    for i, sh in enumerate(shots):
        first_of.setdefault(sh["hoi"], sh["start"])
    for r in canh.get("sfx", []):
        k = r["khi"]
        if k == "dau":
            ev.append((0.0, r["loai"]))
        elif k == "moi-canh":
            ev += [(sh["start"], r["loai"]) for sh in shots[1:]]
        elif k.startswith("hoi-"):
            h = int(k.split("-")[1])
            if h in first_of:
                ev.append((first_of[h], r["loai"]))
    return [(t, expr[n][0]) for t, n in ev if n in expr]


def mix_audio(project, sents, sfx, total, out_wav):
    DUR = math.ceil(total * 10) / 10
    inputs = ["-f", "lavfi", "-i", f"aevalsrc='(0.03*sin(2*PI*110*t)+0.02*sin(2*PI*164.81*t))*(0.6+0.4*sin(2*PI*0.1*t))':s=44100:d={DUR}"]
    filt = ["[0:a]volume=0.5[bed]"]
    labels = ["[bed]"]
    for i, (t, ex) in enumerate(sfx, 1):
        inputs += ["-f", "lavfi", "-i", ex]
        ms = int(t * 1000)
        filt.append(f"[{i}:a]adelay={ms}|{ms},volume=0.8[x{i}]")
        labels.append(f"[x{i}]")
    base = len(sfx) + 1
    voiced = [s for s in sents if s["file"]]
    for j, s in enumerate(voiced):
        inputs += ["-i", s["file"]]
        ms = int(s["start"] * 1000)
        filt.append(f"[{base + j}:a]adelay={ms}|{ms},volume=1.6[v{j}]")
        labels.append(f"[v{j}]")
    n = len(labels)
    filt.append(f"{''.join(labels)}amix=inputs={n}:normalize=0,afade=t=in:d=0.4,afade=t=out:st={DUR - 1.2}:d=1.2,alimiter=limit=0.92,atrim=0:{DUR}[a]")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[a]", "-ar", "44100", out_wav], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("ffmpeg trộn âm lỗi: " + r.stderr[-400:])
    return len(voiced)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    name = os.path.basename(project)
    script, canh = load(os.path.join(project, "script.json")), load(os.path.join(project, "canh.json"))
    fps = canh.get("fps", 30)
    sents, total = build_timeline(script, project)
    shots = build_shots(canh, sents, total)
    plates = [Plate(project, sh) for sh in shots]
    layers = make_layers(shots, sents)
    out_dir = os.path.join(project, "out")
    os.makedirs(out_dir, exist_ok=True)
    real = sum(1 for s in sents if s["file"])
    with open(os.path.join(out_dir, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"total": round(total, 2), "giong_that": real, "cau": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k != "file"} for s in sents],
                   "canh": [{"hoi": s["hoi"], "anh": s["anh"], "start": round(s["start"], 2), "end": round(s["end"], 2)} for s in shots]}, f, ensure_ascii=False, indent=1)
    print(f"{len(sents)} câu, {len(shots)} cảnh, {total:.1f}s; giọng thật: {real}/{len(sents)} câu" + ("" if real else " (CHƯA có giọng — ước lượng thời lượng theo chữ)"))
    if a.preview:
        pdir = os.path.join(out_dir, "preview")
        os.makedirs(pdir, exist_ok=True)
        for i, sh in enumerate(shots):
            t = sh["start"] + min(0.6, (sh["end"] - sh["start"]) / 2)
            render_state(shots, plates, sents, layers, t).save(os.path.join(pdir, f"canh{i + 1:02d}.jpg"), quality=90)
        print(f"✓ {len(shots)} ảnh xem thử → {pdir}")
        return
    wav = os.path.join(out_dir, "audio.wav")
    mix_audio(project, sents, sfx_inputs(canh, shots), total, wav)
    out = os.path.join(out_dir, f"{name}.mp4")
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav,
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = int(total * fps)
    for i in range(n):
        enc.stdin.write(render_state(shots, plates, sents, layers, i / fps).tobytes())
        if i % (fps * 10) == 0:
            print(f"  {i / fps:5.0f}s / {total:.0f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg ghép video lỗi")
    print(f"✓ {out}")


if __name__ == "__main__":
    main()
