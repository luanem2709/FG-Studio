/**
 * Xuất FILE NGUỒN GIỌNG NÓI để tự tạo giọng ở nơi khác (không gửi gì đi đâu):
 *   node tools/export-voice-src.mjs projects/<tên>
 * Ra:  <dự án>/giong-noi/giong-noi.txt   — mỗi câu một dòng (đã áp từ điển phát âm), dán thẳng vào công cụ tạo giọng
 *      <dự án>/giong-noi/giong-noi.csv   — id, nhịp, câu gốc (cho phụ đề), câu để đọc, ký tự, giây ước tính
 *      <dự án>/giong-noi/theo-nhip.txt   — mỗi nhịp một đoạn (nếu muốn tạo giọng theo từng đoạn)
 * Tên file giọng khi tự tạo: đặt theo id (c01.mp3, c02.mp3, …) rồi bỏ vào <dự án>/giong-noi/audio/ — tools/voice.py/timing sẽ đọc lại sau.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const project = path.resolve(process.argv[2] ?? "");
if (!process.argv[2]) { console.error("Dùng: node tools/export-voice-src.mjs projects/<tên>"); process.exit(2); }

const script = JSON.parse(fs.readFileSync(path.join(project, "script.json"), "utf8"));
const lexicon = Object.fromEntries(Object.entries(JSON.parse(fs.readFileSync(path.join(root, "voices", "lexicon.json"), "utf8"))).filter(([k]) => !k.startsWith("_")));
const keys = Object.keys(lexicon).sort((a, b) => b.length - a.length).map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
const re = keys.length ? new RegExp(`(?<![\\p{L}\\p{N}])(${keys.join("|")})(?![\\p{L}\\p{N}])`, "giu") : null;
const lower = Object.fromEntries(Object.entries(lexicon).map(([k, v]) => [k.toLowerCase(), v]));
const say = (t) => (re ? t.replace(re, (m) => lower[m.toLowerCase()] ?? m) : t);
const CPS = 11.5;

const rows = [];
let n = 0;
for (const [bi, b] of script.beats.entries()) {
  for (const s of b.text.trim().split(/(?<=[.!?…])\s+/).filter(Boolean)) {
    n++;
    rows.push({ id: `c${String(n).padStart(2, "0")}`, beat: b.k, hoi: bi + 1, text: s, say: say(s) });
  }
}
const out = path.join(project, "giong-noi");
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, "giong-noi.txt"), rows.map((r) => r.say).join("\n") + "\n", "utf8");
const csv = ["id,hoi,nhip,ky_tu,giay_uoc_tinh,cau_goc,cau_de_doc", ...rows.map((r) => [r.id, r.hoi, r.beat, r.say.length, (r.say.length / CPS).toFixed(1), JSON.stringify(r.text), JSON.stringify(r.say)].join(","))];
fs.writeFileSync(path.join(out, "giong-noi.csv"), "﻿" + csv.join("\n") + "\n", "utf8"); // BOM để Excel đọc đúng tiếng Việt
const byBeat = script.beats.map((b, i) => `# Hồi ${i + 1} — ${b.k}\n${rows.filter((r) => r.hoi === i + 1).map((r) => r.say).join(" ")}\n`);
fs.writeFileSync(path.join(out, "theo-nhip.txt"), byBeat.join("\n"), "utf8");
const total = rows.reduce((a, r) => a + r.say.length, 0);
console.log(`${rows.length} câu, ${total} ký tự (~${Math.round(total / CPS)} s) → ${out}`);
