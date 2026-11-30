/**
 * Kiểm character bible + hồ sơ giọng:  node tools/check-bible.mjs
 * - mỗi nhân vật trong characters/index.json có file <id>.json, id khớp, không trùng
 * - màu hợp lệ #RRGGBB, vai/kiểu hợp lệ, giọng tồn tại trong voices/profiles.json
 * - mục lục khớp file (tên, kiểu, giọng)
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const VAI = ["nguoi-ke", "chinh", "phu", "dam-dong", "ac"];
const KIEU = ["plush", "blocky", "none"];
const HEX = /^#[0-9a-fA-F]{6}$/;
const ID = /^[a-z0-9][a-z0-9-]{1,30}$/;
const COLOR_KEYS = ["da", "ao", "tay_ao", "quan", "giay", "mau_toc"];

export function checkBible(root) {
  const errors = [];
  const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), "utf8"));
  let index, voices;
  try { index = read("characters/index.json"); } catch (e) { return [`không đọc được characters/index.json: ${e.message}`]; }
  try { voices = read("voices/profiles.json"); } catch (e) { return [`không đọc được voices/profiles.json: ${e.message}`]; }
  const voiceIds = Object.keys(voices.profiles ?? {});
  if (!voiceIds.includes(voices.default)) errors.push(`voices.default "${voices.default}" không có trong profiles`);
  for (const [id, p] of Object.entries(voices.profiles ?? {})) {
    if (!p.voice || !/^[a-z]{2}-[A-Z]{2}-\w+Neural$/.test(p.voice)) errors.push(`giọng ${id}: voice "${p.voice}" sai dạng edge-tts`);
    if (!/^[+-]\d+%$/.test(p.rate ?? "")) errors.push(`giọng ${id}: rate "${p.rate}" phải dạng "-10%"`);
    if (!/^[+-]\d+Hz$/.test(p.pitch ?? "")) errors.push(`giọng ${id}: pitch "${p.pitch}" phải dạng "-4Hz"`);
  }
  const seen = new Set();
  for (const e of index.nhan_vat ?? []) {
    if (!ID.test(e.id)) { errors.push(`id "${e.id}" sai dạng`); continue; }
    if (seen.has(e.id)) errors.push(`id trùng: ${e.id}`);
    seen.add(e.id);
    let c;
    try { c = read(`characters/${e.id}.json`); } catch { errors.push(`thiếu file characters/${e.id}.json`); continue; }
    if (c.id !== e.id) errors.push(`${e.id}: id trong file là "${c.id}"`);
    if (c.ten !== e.ten) errors.push(`${e.id}: tên lệch giữa index ("${e.ten}") và file ("${c.ten}")`);
    if (!VAI.includes(c.vai)) errors.push(`${e.id}: vai "${c.vai}" không hợp lệ`);
    if (!KIEU.includes(c.kieu)) errors.push(`${e.id}: kieu "${c.kieu}" không hợp lệ`);
    if (c.kieu !== e.kieu) errors.push(`${e.id}: kiểu lệch index/file`);
    if (!voiceIds.includes(c.giong)) errors.push(`${e.id}: giọng "${c.giong}" không có trong voices/profiles.json`);
    if (c.giong !== e.giong) errors.push(`${e.id}: giọng lệch index/file`);
    for (const k of COLOR_KEYS) if (c.dang?.[k] !== undefined && !HEX.test(c.dang[k])) errors.push(`${e.id}: dang.${k} "${c.dang[k]}" không phải #RRGGBB`);
    for (const k of ["bang_mau_ao", "bang_mau_da"]) for (const col of c.dang?.[k] ?? []) if (!HEX.test(col)) errors.push(`${e.id}: dang.${k} có màu sai "${col}"`);
    for (const [name, v] of Object.entries(c.bien_the ?? {})) for (const [k, col] of Object.entries(v)) if (/^(ao|tay_ao|quan|ca_vat|co)$/.test(k) && !HEX.test(col)) errors.push(`${e.id}: bien_the.${name}.${k} sai màu`);
    for (const rel of Object.keys(c.quan_he ?? {})) if (!(index.nhan_vat ?? []).some((x) => x.id === rel)) errors.push(`${e.id}: quan_he trỏ tới id không có: ${rel}`);
  }
  return errors;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  const errs = checkBible(root);
  for (const e of errs) console.log(`ERR  ${e}`);
  console.log(errs.length ? `✗ ${errs.length} lỗi` : "✓ character bible + hồ sơ giọng hợp lệ");
  process.exit(errs.length ? 1 : 0);
}
