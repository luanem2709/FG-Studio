/**
 * Kiểm lời đọc theo công thức Bin — kiểm nhanh cấu trúc trước khi dựng.
 *   node tools/script-lint.mjs projects/<tên>/script.json
 * script.json: { "title": "...", "giong"?: "<id hồ sơ giọng>", "beats": [ { "k": "hook|world|stake|incident|clock|twist|moral|bookend", "who"?: "<id nhân vật>", "text": "..." } ] }
 * Thoát mã 1 nếu có LỖI (ERR); cảnh báo (WARN) không chặn.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const KINDS = ["hook", "world", "stake", "incident", "clock", "twist", "moral", "bookend"];
export const CPS = 11.5; // ký tự/giây khi đọc theo hồ sơ mặc định (đo từ kênh mẫu ≈ 12, hơi chậm hơn cho an toàn)
const FILLERS = ["rất", "vô cùng", "cực kỳ", "khá là", "thực sự", "hết sức"];
const STOP = new Set(["và", "là", "của", "có", "không", "một", "những", "các", "này", "đó", "ở", "với", "cho", "thì", "mà", "bị", "được", "ra", "vào", "khi", "như", "nếu", "sẽ", "đã", "tôi", "bạn", "người"]);

const sentences = (t) => t.split(/(?<=[.!?…])\s+/).map((s) => s.trim()).filter(Boolean);
const words = (t) => t.split(/\s+/).filter(Boolean);
const tokens = (t) => t.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, " ").split(/\s+/).filter((w) => w.length >= 2 && !STOP.has(w));

/** @returns {{errors:string[], warnings:string[], stats:object}} */
export function lintScript(script, opts = {}) {
  const errors = [];
  const warnings = [];
  const beats = Array.isArray(script?.beats) ? script.beats : null;
  if (!beats || beats.length === 0) return { errors: ["thiếu mảng beats"], warnings, stats: {} };
  beats.forEach((b, i) => {
    if (!KINDS.includes(b?.k)) errors.push(`beat ${i + 1}: k "${b?.k}" không hợp lệ (cho phép: ${KINDS.join(", ")})`);
    if (typeof b?.text !== "string" || !b.text.trim()) errors.push(`beat ${i + 1}: text rỗng`);
  });
  if (errors.length) return { errors, warnings, stats: {} };

  // thứ tự và đủ nhịp
  const order = beats.map((b) => KINDS.indexOf(b.k));
  if (beats[0].k !== "hook") errors.push("beat đầu phải là hook (câu đầu = luật thế giới + hậu quả)");
  if (beats[beats.length - 1].k !== "bookend") errors.push("beat cuối phải là bookend (lặp lại hook với nghĩa mới)");
  for (let i = 1; i < order.length; i++) if (order[i] < order[i - 1]) errors.push(`beat ${i + 1} (${beats[i].k}) đứng sai thứ tự sau ${beats[i - 1].k}`);
  for (const k of KINDS) if (!beats.some((b) => b.k === k)) errors.push(`thiếu nhịp ${k}`);

  // hook
  const hookSents = sentences(beats[0].text);
  if (hookSents.length > 2) errors.push(`hook có ${hookSents.length} câu — chỉ nên 1–2 câu để vào chuyện ngay`);
  if (!/^Ở [^,]{3,50},/u.test(beats[0].text.trim())) warnings.push('hook không theo mẫu "Ở <nơi> này, <luật>" (không bắt buộc, nhưng là mẫu hiệu quả nhất của kênh mẫu)');

  // độ dài
  const all = beats.map((b) => b.text.trim()).join(" ");
  const chars = all.length;
  const sec = chars / CPS;
  if (chars < 600 || chars > 2600) errors.push(`dài ${chars} ký tự (~${sec.toFixed(0)} s) — ngoài khoảng 600–2600`);
  else if (chars < 1300 || chars > 2100) warnings.push(`dài ${chars} ký tự (~${sec.toFixed(0)} s) — mục tiêu 1300–2100 (≈ 2:00–3:00)`);

  // câu
  const sents = sentences(all);
  const lens = sents.map((s) => words(s).length);
  const avg = lens.reduce((a, b) => a + b, 0) / lens.length;
  const longest = Math.max(...lens);
  if (longest > 32) errors.push(`có câu ${longest} từ — quá dài, hãy cắt: "${sents[lens.indexOf(longest)].slice(0, 60)}…"`);
  if (avg > 16) warnings.push(`trung bình ${avg.toFixed(1)} từ/câu (mục tiêu ≤ 16, kênh mẫu ~10–14)`);
  const lower = all.toLowerCase();
  const fillerHits = FILLERS.reduce((n, f) => n + (lower.split(f).length - 1), 0);
  if (fillerHits > 2) warnings.push(`${fillerHits} từ đệm/tính từ mạnh (${FILLERS.join(", ")}) — hãy thay bằng hành động cụ thể`);

  // clock: số/đếm và câu ngắn dần
  const clock = beats.filter((b) => b.k === "clock").map((b) => b.text).join(" ");
  if (!/\d|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười/iu.test(clock)) warnings.push("nhịp clock không có số/mốc giờ — kéo căng nhờ đếm ngược");
  const clockAvg = words(clock).length / Math.max(1, sentences(clock).length);
  if (clockAvg > 12) warnings.push(`nhịp clock trung bình ${clockAvg.toFixed(1)} từ/câu — nên cụt hơn (≤ 12)`);

  // bookend lặp hook (gieo-gặt)
  const hookTok = new Set(tokens(beats[0].text));
  const shared = tokens(beats[beats.length - 1].text).filter((t) => hookTok.has(t));
  if (new Set(shared).size < 3) errors.push(`bookend chỉ chung ${new Set(shared).size} từ khoá với hook (cần ≥ 3) — hãy lặp lại câu hook với nghĩa mới`);

  // nhân vật tồn tại
  if (opts.characterIds) for (const [i, b] of beats.entries()) if (b.who && !opts.characterIds.includes(b.who)) errors.push(`beat ${i + 1}: who "${b.who}" không có trong characters/index.json`);

  return { errors, warnings, stats: { beats: beats.length, chars, seconds: Math.round(sec), sentences: sents.length, avgWords: Number(avg.toFixed(1)), longest } };
}

function main() {
  const file = process.argv[2];
  if (!file) {
    console.error("Dùng: node tools/script-lint.mjs projects/<tên>/script.json");
    process.exit(2);
  }
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  let ids;
  try {
    ids = JSON.parse(fs.readFileSync(path.join(root, "characters", "index.json"), "utf8")).nhan_vat.map((c) => c.id);
  } catch { /* không có bible */ }
  const r = lintScript(JSON.parse(fs.readFileSync(file, "utf8")), { characterIds: ids });
  for (const e of r.errors) console.log(`ERR   ${e}`);
  for (const w of r.warnings) console.log(`WARN  ${w}`);
  console.log(r.errors.length ? `✗ ${r.errors.length} lỗi` : "✓ đạt cấu trúc", JSON.stringify(r.stats));
  process.exit(r.errors.length ? 1 : 0);
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
