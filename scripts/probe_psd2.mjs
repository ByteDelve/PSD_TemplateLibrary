#!/usr/bin/env node
/**
 * probe_psd2.mjs —— 精简受控探测（第一轮 12600 次 HEAD 全部 404，含真实 200 基线对照）
 * 走 curl 子进程：单线程、200ms 间隔、只试 registry.json 已公开的 200 个文件名。
 */
import fs from 'node:fs';
import { execFile } from 'node:child_process';

const HOST = 'https://www.filzra.com';
const reg = JSON.parse(fs.readFileSync(process.argv[2] || './kyc/registry.json', 'utf8'));
const outJson = process.argv[3] || './psd_probe2.json';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function head(url) {
  return new Promise((resolve) => {
    execFile('curl.exe', ['-s', '-o', 'NUL', '-w', '%{http_code} %{content_type} %{size_download}', '-A', UA, '-I', '--max-time', '20', url],
      { timeout: 25000 }, (err, stdout) => resolve((stdout || '').trim() || 'ERR'));
  });
}

// 只保留两类前缀：kyc 子应用内 + 上传目录（第一轮验证过其余前缀无独立意义）
const PREFIXES = ['/kyc/templates/{slug}/', '/kyc/templates/', '/kyc/', '/wp-content/uploads/', '/wp-content/uploads/2023/08/', '/wp-content/uploads/psd/'];

const hits = [];
let n = 0;
const total = reg.length * PREFIXES.length;
for (const t of reg) {
  for (const p of PREFIXES) {
    const url = HOST + encodeURI(p.replace('{slug}', t.slug) + t.source);
    const res = await head(url);
    n++;
    if (!res.startsWith('404')) {
      hits.push({ slug: t.slug, url, res });
      console.log('HIT', res, url);
    }
    if (n % 200 === 0) console.log(`progress ${n}/${total} hits=${hits.length}`);
    await sleep(200);
  }
}
fs.writeFileSync(outJson, JSON.stringify({ probes: n, hits, ts: new Date().toISOString() }, null, 2));
console.log(`done probes=${n} hits=${hits.length}`);
