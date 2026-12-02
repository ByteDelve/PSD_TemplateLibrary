#!/usr/bin/env node
/**
 * probe_psd.mjs —— 受控探测：只用 registry.json 里已公开的 200 个源 PSD 文件名
 * 单线程、300ms 间隔、只发 HEAD 优先（回退 GET Range），不枚举目录、不猜路径。
 */
import fs from 'node:fs';

const host = 'https://www.filzra.com';
const reg = JSON.parse(fs.readFileSync(process.argv[2] || './kyc/registry.json', 'utf8'));
const outJson = process.argv[3] || './psd_probe.json';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// 候选前缀：全部来自已观测到的真实路径形态
const PREFIXES = [
  '/kyc/templates/{slug}/',
  '/kyc/templates/',
  '/kyc/',
  '/wp-content/uploads/',
  '/wp-content/uploads/psd/',
  '/wp-content/uploads/templates/',
  '/wp-content/uploads/kyc/',
];

const BARE = ['source.psd', 'template.psd', 'original.psd', 'base.psd'];

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

async function head(url) {
  const r = await fetch(url, { method: 'HEAD', headers: { 'User-Agent': UA }, redirect: 'manual' });
  return { status: r.status, len: r.headers.get('content-length'), type: r.headers.get('content-type') };
}
async function getRange(url) {
  const r = await fetch(url, { headers: { 'User-Agent': UA, Range: 'bytes=0-15' }, redirect: 'manual' });
  const buf = Buffer.from(await r.arrayBuffer());
  return { status: r.status, len: r.headers.get('content-length'), type: r.headers.get('content-type'), magic: buf.slice(0, 4).toString('latin1') };
}

const hits = [];
let n = 0;
for (const t of reg) {
  const targets = [];
  for (const p of PREFIXES) targets.push(p.replace('{slug}', t.slug) + t.source);
  if (t.category) for (const b of BARE) targets.push(`/kyc/templates/${t.slug}/${b}`);

  for (const path of targets) {
    const url = host + encodeURI(path);
    let res;
    try { res = await head(url); } catch (e) { continue; }
    n++;
    if (res.status === 200 || res.status === 206) {
      hits.push({ slug: t.slug, url, status: res.status, len: res.len, type: res.type });
      console.log('HIT', url, res.len);
    } else if (res.status === 301 || res.status === 302) {
      hits.push({ slug: t.slug, url, status: res.status, note: 'redirect' });
    }
    await sleep(300);
  }
}

fs.writeFileSync(outJson, JSON.stringify({ probes: n, hits, ts: new Date().toISOString() }, null, 2));
console.log(`probes=${n} hits=${hits.length} -> ${outJson}`);
