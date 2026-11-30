import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { fileURLToPath } from "node:url";
import { lintScript, KINDS } from "../tools/script-lint.mjs";
import { checkBible } from "../tools/check-bible.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const sample = JSON.parse(fs.readFileSync(path.join(root, "projects", "mau-giong-noi", "script.json"), "utf8"));
const ids = JSON.parse(fs.readFileSync(path.join(root, "characters", "index.json"), "utf8")).nhan_vat.map((c) => c.id);
const clone = () => JSON.parse(JSON.stringify(sample));

test("kịch bản mẫu đạt cấu trúc, không cảnh báo", () => {
  const r = lintScript(sample, { characterIds: ids });
  assert.deepEqual(r.errors, []);
  assert.deepEqual(r.warnings, []);
  assert.ok(r.stats.seconds >= 100 && r.stats.seconds <= 180);
});

test("thiếu nhịp / sai thứ tự / sai nhịp đầu-cuối bị chặn", () => {
  const s = clone();
  s.beats = s.beats.filter((b) => b.k !== "twist");
  assert.ok(lintScript(s).errors.some((e) => e.includes("thiếu nhịp twist")));
  const o = clone();
  [o.beats[1], o.beats[2]] = [o.beats[2], o.beats[1]];
  assert.ok(lintScript(o).errors.some((e) => e.includes("sai thứ tự")));
  const h = clone();
  h.beats[0].k = "world";
  assert.ok(lintScript(h).errors.some((e) => e.includes("beat đầu phải là hook")));
  const bad = clone();
  bad.beats[3].k = "xyz";
  assert.ok(lintScript(bad).errors.some((e) => e.includes("không hợp lệ")));
  assert.equal(KINDS.length, 8);
});

test("hook dài dòng, bookend không lặp hook, câu quá dài, who lạ đều bị bắt", () => {
  const a = clone();
  a.beats[0].text = "Ở thị trấn này có luật. Luật rất lạ. Ai cũng biết. Không ai dám nói.";
  assert.ok(lintScript(a).errors.some((e) => e.includes("hook có")));
  const b = clone();
  b.beats[7].text = "Tôi về nhà và ngủ một giấc thật ngon lành đến sáng.";
  assert.ok(lintScript(b).errors.some((e) => e.includes("bookend chỉ chung")));
  const c = clone();
  c.beats[1].text = Array.from({ length: 40 }, (_, i) => `từ${i}`).join(" ") + ".";
  assert.ok(lintScript(c).errors.some((e) => e.includes("quá dài")));
  const d = clone();
  d.beats[2].who = "ai-do";
  assert.ok(lintScript(d, { characterIds: ids }).errors.some((e) => e.includes("không có trong characters")));
});

test("quá ngắn bị lỗi; hơi dài/ngắn và từ đệm chỉ cảnh báo", () => {
  const s = clone();
  for (const b of s.beats) b.text = b.text.split(". ")[0] + ".";
  assert.ok(lintScript(s).errors.some((e) => e.includes("ký tự")));
  const f = clone();
  f.beats[1].text += " Rất rất vô cùng cực kỳ khá là thực sự.";
  assert.ok(lintScript(f).warnings.some((w) => w.includes("từ đệm")));
});

test("character bible + hồ sơ giọng hợp lệ; lỗi màu/giọng/id được phát hiện", () => {
  assert.deepEqual(checkBible(root), []);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "bible-"));
  fs.cpSync(path.join(root, "characters"), path.join(tmp, "characters"), { recursive: true });
  fs.cpSync(path.join(root, "voices"), path.join(tmp, "voices"), { recursive: true });
  const f = path.join(tmp, "characters", "bin.json");
  const c = JSON.parse(fs.readFileSync(f, "utf8"));
  c.dang.ao = "đỏ";
  c.giong = "giong-khong-co";
  c.quan_he = { "ai-do": "x" };
  fs.writeFileSync(f, JSON.stringify(c));
  const errs = checkBible(tmp);
  assert.ok(errs.some((e) => e.includes("dang.ao")));
  assert.ok(errs.some((e) => e.includes("không có trong voices")));
  assert.ok(errs.some((e) => e.includes("quan_he")));
  fs.rmSync(tmp, { recursive: true, force: true });
});
