/**
 * measure.mjs —— 量每个模板每个字段在样例数据下的实际宽度，
 * 输出 maxWidth（到右边界可用空间）与 fill（当前占用比例），用于写回 layout。
 * 用法: node measure.mjs [slugOrAll] [assetDir]
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync } from 'node:child_process';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const arg = process.argv[2] || 'all';
const dir = process.argv[3] || './kyc';
const reg = JSON.parse(fs.readFileSync(path.join(dir, 'registry.json'), 'utf8'));
const pick = arg === 'all' ? reg : reg.filter(t => t.slug === arg);

const jobs = pick.map(t => {
  const L = JSON.parse(fs.readFileSync(path.join(dir, `${t.slug}-layout.json`), 'utf8'));
  return {
    slug: t.slug, W: L.width, H: L.height, fields: L.fields || {},
    sample: (L.sampleData || [])[0] || {},
    fonts: [...new Set(Object.values(L.fields || {}).map(f => f && f.font).filter(Boolean))],
  };
});

const html = `<!doctype html><meta charset="utf-8">
<style>
@font-face{font-family:'CourierLocal';src:url('./fonts/cour_clean.ttf')}
@font-face{font-family:'OCRBReal';src:url('./fonts/OCR-b-clean.ttf')}
@font-face{font-family:'SimSunReal';src:url('./fonts/simsun_clean.ttf')}
@font-face{font-family:'XingkaiSig';src:url('./fonts/STXINGKA.TTF')}
</style><script>
const JOBS = ${JSON.stringify(jobs)};
(async () => {
  await document.fonts.ready;
  const c = document.createElement('canvas').getContext('2d');
  const out = {};
  for (const j of JOBS) {
    out[j.slug] = { W: j.W, fields: {} };
    for (const [k, f] of Object.entries(j.fields)) {
      if (!f || f.x == null) continue;
      const t = j.sample[k] != null ? String(j.sample[k]) : '';
      c.font = f.font || '16px sans-serif';
      try { if (f.letterSpacing) c.letterSpacing = f.letterSpacing; } catch (e) {}
      const w = t ? c.measureText(t).width : 0;
      const space = Math.max(0, j.W - f.x - 8);
      out[j.slug].fields[k] = { text: t, width: Math.round(w * 10) / 10, space, fill: space ? Math.round((w / space) * 100) : 0 };
    }
  }
  document.title = 'DONE' + JSON.stringify(out);
})();
</script>`;

const tmp = path.join(os.tmpdir(), `measure-${Date.now()}.html`);
fs.writeFileSync(tmp, html, 'utf8');
const page = tmp.replace(/\\/g, '/');
const r = spawnSync(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--allow-file-access-from-files',
  '--virtual-time-budget=20000', '--dump-dom', 'file:///' + page],
  { encoding: 'utf8', maxBuffer: 512 * 1024 * 1024, cwd: path.resolve(dir) });
const m = (r.stdout || '').match(/DONE(\{.*\})/s);
if (!m) { console.error('measure failed'); console.error((r.stderr || '').slice(0, 400)); process.exit(1); }
const res = JSON.parse(m[1]);
fs.writeFileSync('./measure.json', JSON.stringify(res, null, 2));
for (const [slug, v] of Object.entries(res)) {
  const bad = Object.entries(v.fields).filter(([, f]) => f.fill > 85 && f.text);
  if (bad.length) {
    console.log(`\n## ${slug}  (W=${v.W})`);
    for (const [k, f] of Object.entries(v.fields)) if (f.text)
      console.log(`  ${k.padEnd(14)} "${f.text.slice(0, 34)}" w=${f.width} space=${f.space} fill=${f.fill}%${f.fill > 85 ? '  ⚠' : ''}`);
  }
}
console.log('\nsaved -> ./measure.json');
