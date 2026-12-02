/**
 * autofit.mjs —— 扫描全部模板，给每个字段写回 maxWidth / maxCharsPerLine，
 * 并把 limit.json 存下来（不影响原始 layout.json，渲染器按 limit 覆盖）。
 *
 * 用法:
 *   node autofit.mjs           # 生成/刷新 limit.json
 *
 * 规则:
 *   1) 单行字段 → maxWidth = 到画布右边界的可用宽度（保留 8px 内边距）
 *   2) 多行字段（address 等有 maxCharsPerLine/lineHeight 的）
 *      → maxCharsPerLine 提到 34，lineHeight 保留，让长地址折 3 行而不是被砍
 */

import fs from 'node:fs';
import path from 'node:path';

const dir = './kyc';
const reg = JSON.parse(fs.readFileSync(path.join(dir, 'registry.json'), 'utf8'));
const LIMIT = {};

// 多行字段的识别与调参
const MULTILINE = /^(address|addr|homeAddress|fullAddress|residentialAddress)$/i;

for (const t of reg) {
  const L = JSON.parse(fs.readFileSync(path.join(dir, `${t.slug}-layout.json`), 'utf8'));
  const W = L.width, H = L.height;
  const fields = L.fields || {};
  const patch = {};

  for (const [k, f] of Object.entries(fields)) {
    if (!f || f.x == null) continue;

    if (MULTILINE.test(k) || f.maxCharsPerLine || f.lineHeight) {
      const cpl = Math.max(f.maxCharsPerLine || 0, 34);
      const lh = f.lineHeight || 18;
      const maxLines = Math.max(1, Math.floor((H - f.y - 10) / lh));
      patch[k] = { maxCharsPerLine: cpl, lineHeight: lh, maxLines };
    } else {
      // 单行：右边界减 8px
      patch[k] = { maxWidth: Math.max(30, Math.round(W - f.x - 8)) };
    }
  }
  LIMIT[t.slug] = patch;
}

fs.writeFileSync('./limit.json', JSON.stringify(LIMIT, null, 1));
const n = Object.values(LIMIT).reduce((a, p) => a + Object.keys(p).length, 0);
console.log(`templates=${reg.length} fields=${n} -> ./limit.json`);
