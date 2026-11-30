"""Dựng video dọc 9:16 từ ẢNH TĨNH + lời đọc: zoom punch-in theo câu, phụ đề giữa màn hình, chữ lớn đầu hồi, SFX tổng hợp.

  python tools/dung-anh.py projects/<tên>                 # video đầy đủ → <dự án>/out/<tên>.mp4
  python tools/dung-anh.py projects/<tên> --preview       # chỉ 1 ảnh mỗi cảnh → <dự án>/out/preview/ (vài giây)

Đầu vào : <dự án>/script.json (beats → các hồi), <dự án>/canh.json (phân cảnh), <dự án>/hinh/*.png,
          <dự án>/giong-noi/audio/cNN.mp3|wav|m4a (giọng bạn tự tạo, đặt theo mã câu c01…; thiếu thì ước lượng thời lượng theo chữ và video chạy KHÔNG có giọng)
Chữ: phụ đề cụm 1–3 từ nảy lên ở 2/3 khung hình (từ khoá `tu_khoa` tô đỏ), nhãn chữ đỏ nghiêng đầu hồi. Chuyển động: lia/zoom, rung tay, phóng vào cảnh, nháy trắng khi cắt, đường tốc độ, emote nảy (khai báo trong canh.json).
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


def font(size):
    return ImageFont.truetype(FONT, size)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


RED = (255, 52, 52)


def words_layer(words, size=88, stroke=13, gap=0.28):
    """Một dòng chữ viền đen; mỗi từ có màu riêng (words = [(chữ, màu)])."""
    fnt = font(size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sp = d0.textlength(" ", font=fnt) * (1 + gap - 0.28)
    widths = [d0.textlength(w, font=fnt) for w, _ in words]
    total = sum(widths) + sp * (len(words) - 1)
    img = Image.new("RGBA", (int(total) + 2 * stroke + 24, int(size * 1.3) + 2 * stroke), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = stroke + 12
    for (w, col), ww in zip(words, widths):
        d.text((x, stroke), w, font=fnt, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
        x += ww + sp
    return img


def label_layer(text, width=900):
    """Chữ nhãn trong cảnh: đỏ, viền đen dày, bóng đổ, nghiêng nhẹ (như 'CẮM DAO KÉO' của kênh mẫu)."""
    size = 104 if len(text) <= 24 else 88 if len(text) <= 34 else 76
    stroke = 14
    fnt = font(size)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if d0.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    lh = int(size * 1.08)
    img = Image.new("RGBA", (width + 80, lh * len(lines) + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=fnt)
        x, y = (img.width - tw) / 2, 20 + i * lh
        d.text((x + 8, y + 10), ln, font=fnt, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        d.text((x, y), ln, font=fnt, fill=RED, stroke_width=stroke, stroke_fill=(255, 255, 255))
        d.text((x, y), ln, font=fnt, fill=RED, stroke_width=0)
    return img.rotate(-3, resample=Image.BICUBIC, expand=True)


def emote_layer(ch, color):
    fnt = font(190)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = d0.textlength(ch, font=fnt)
    img = Image.new("RGBA", (int(tw) + 70, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((35, 20), ch, font=fnt, fill=hexrgb(color), stroke_width=16, stroke_fill=(0, 0, 0))
    return img.rotate(8, resample=Image.BICUBIC, expand=True)


def speed_layers(n=4, seed=7):
    """Vài khung 'đường tốc độ' tỏa từ giữa ra (lật qua lại để rung)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx, cy = W / 2, H * 0.42
        for _ in range(90):
            ang = rng.uniform(0, 2 * math.pi)
            r0, r1 = rng.uniform(0.45, 0.7) * W, 1.6 * W
            w = rng.uniform(0.004, 0.016)
            a1, a2 = ang - w, ang + w
            pts = [(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang) * 1.2), (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1) * 1.2), (cx + r1 * math.cos(a2), cy + r1 * math.sin(a2) * 1.2)]
            d.polygon(pts, fill=(255, 255, 255, int(rng.uniform(70, 170))))
        out.append(img)
    return out


class Plate:
    """Một ảnh nguồn đã cắt vùng + dựng khung theo zoom/lia máy/rung."""

    def __init__(self, project, sh):
        im = Image.open(os.path.join(project, "hinh", sh["anh"])).convert("RGB")
        x0, y0, x1, y1 = sh["vung"]
        self.reg = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        self.mode = sh.get("mode", "cover")
        tam = sh.get("tam", [0.5, 0.5])
        self.tam = tam if isinstance(tam[0], list) else [tam, tam]  # [điểm đầu, điểm cuối] — lia máy
        if self.mode == "fit":
            avg = self.reg.resize((1, 1), Image.BOX).getpixel((0, 0))  # nền = màu trung bình, tối đi (không soi gương ảnh chính)
            self.bg = Image.new("RGB", (W, H), tuple(int(v * 0.45) for v in avg))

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

    def frame(self, z, u, shake=(0.0, 0.0)):
        a, b = self.tam
        tam = (a[0] + (b[0] - a[0]) * u + shake[0], a[1] + (b[1] - a[1]) * u + shake[1])
        if self.mode == "cover":
            return self.reg.resize((W, H), Image.BILINEAR, box=self.cover_window(z, tam))
        rw, rh = self.reg.size
        w, h = rw / z, rh / z
        l = min(max(tam[0] * rw - w / 2, 0), rw - w)
        t = min(max(tam[1] * rh - h / 2, 0), rh - h)
        fh = max(1, round(h * W / w))
        fg = self.reg.resize((W, fh), Image.BILINEAR, box=(l, t, l + w, t + h))
        out = self.bg.copy()
        out.paste(fg, (0, (H - fh) // 2))
        return out


def ease(u):
    return 1 - (1 - u) ** 2


def norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def chunk_sentence(s, keys):
    """Chia câu thành cụm 1–3 từ (như phụ đề kênh viral), mốc thời gian theo độ dài từ; từ khoá tô đỏ."""
    words = s["text"].split()
    lens = [len(norm(w)) + 2 for w in words]
    tot = sum(lens)
    starts, acc = [], 0.0
    for l in lens:
        starts.append(s["start"] + s["dur"] * acc / tot)
        acc += l
    toks = [norm(w) for w in words]
    hot = [False] * len(words)
    for k in keys:
        kt = [norm(x) for x in k.split()]
        for i in range(len(toks) - len(kt) + 1):
            if toks[i:i + len(kt)] == kt:
                for j in range(i, i + len(kt)):
                    hot[j] = True
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        text_len = sum(len(words[j]) for j in cur) + len(cur) - 1
        end_punct = bool(re.search(r"[,.:;?!…]$", w))
        if len(cur) >= 3 or text_len >= 17 or end_punct or i == len(words) - 1:
            chunks.append(cur)
            cur = []
    out = []
    for ci, idxs in enumerate(chunks):
        t0 = starts[idxs[0]]
        t1 = starts[chunks[ci + 1][0]] if ci + 1 < len(chunks) else s["start"] + s["dur"] + 0.25
        parts = [(re.sub(r"[.,:;]+$", "", words[j]), RED if hot[j] else WHITE) for j in idxs]
        out.append({"t0": t0, "t1": t1, "words": parts})
    return out


def make_layers(shots, sents, canh):
    keys = [k.lower() for k in canh.get("tu_khoa", [])]
    layers = {"sub": [], "chu": {}, "emote": {}, "speed": speed_layers()}
    for s in sents:
        for ch in chunk_sentence(s, keys):
            layers["sub"].append({**ch, "img": words_layer(ch["words"])})
    layers["sub"].sort(key=lambda c: c["t0"])
    for i, sh in enumerate(shots):
        if sh.get("chu"):
            layers["chu"][i] = label_layer(sh["chu"])
        if sh.get("emote"):
            layers["emote"][i] = emote_layer(sh["emote"]["ky_tu"], sh["emote"].get("mau", "#ffd400"))
    return layers


def pop(dt, dur=0.18, over=1.18):
    """Hệ số phóng 0→over→1 khi xuất hiện."""
    if dt >= dur * 1.8:
        return 1.0
    if dt < dur:
        return over * ease(max(0.0, dt) / dur)
    return over + (1 - over) * ((dt - dur) / (dur * 0.8))


def paste_scaled(img, lay, cx, cy, k):
    if k <= 0.02:
        return
    if abs(k - 1) > 0.01:
        lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BILINEAR)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def render_state(shots, plates, sents, layers, t):
    sh = next((s for s in shots if s["start"] <= t < s["end"]), shots[-1])
    idx = shots.index(sh)
    dt = t - sh["start"]
    u = dt / max(0.001, sh["end"] - sh["start"])
    z0, z1 = sh.get("zoom", [1.0, 1.15])
    z = z0 + (z1 - z0) * ease(min(1.0, max(0.0, u)))
    amp = 0.004
    cur = next((s for s in sh["sents"] if s["start"] - 0.05 <= t < s["start"] + s["dur"] + GAP), None)
    if cur:
        d = t - cur["start"]
        if 0 <= d < 0.25:
            z *= 1 + 0.06 * (1 - d / 0.25) ** 2  # punch-in mỗi câu
            amp += 0.006 * (1 - d / 0.25)
    if idx > 0:
        z *= 1 + 0.10 * math.exp(-dt / 0.12)  # vào cảnh: phóng rồi co lại
        amp += 0.012 * math.exp(-dt / 0.18)
    shake = (amp * (math.sin(t * 23.0) + 0.6 * math.sin(t * 37.0 + 1)), amp * (math.sin(t * 19.0 + 2) + 0.6 * math.sin(t * 31.0)))
    img = plates[idx].frame(z, ease(min(1.0, max(0.0, u))), shake)
    if "speed" in sh.get("hieu_ung", []) and dt < 1.6:
        img.paste(layers["speed"][int(t * 14) % len(layers["speed"])], (0, 0), layers["speed"][int(t * 14) % len(layers["speed"])])
    if idx > 0 and dt < 0.12:  # nháy trắng khi cắt
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.55 * (1 - dt / 0.12))
    if idx in layers["chu"] and dt < 3.2:
        k = pop(dt, 0.2, 1.22) * (1 if dt < 2.8 else max(0.0, 1 - (dt - 2.8) / 0.4))
        paste_scaled(img, layers["chu"][idx], W / 2, 520 + 8 * math.sin(t * 6), k)
    if idx in layers["emote"] and dt > 0.35:
        ex, ey = sh["emote"].get("vi_tri", [0.75, 0.3])
        k = pop(dt - 0.35, 0.18, 1.3) * (1 + 0.06 * math.sin(t * 13))
        paste_scaled(img, layers["emote"][idx], ex * W, ey * H, k)
    ch = next((c for c in layers["sub"] if c["t0"] <= t < c["t1"]), None)
    if ch:
        paste_scaled(img, ch["img"], W / 2, 1320, pop(t - ch["t0"], 0.12, 1.12))
    return img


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
    layers = make_layers(shots, sents, canh)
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
