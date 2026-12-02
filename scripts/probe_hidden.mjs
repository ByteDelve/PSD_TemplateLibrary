/**
 * probe_hidden.mjs —— 探测 /kyc/templates/ 下未列入 registry.json 的隐藏模板
 *
 * 思路：Filzra 卡片后的销售页标题里有 103 条含 "Passport"，而 /kyc/ 只有 63 套。
 * 差额说明可能有 slug 未注册进 registry。用国家代码 × 文档类型组合枚举，
 * 以 layout.json 是否存在（200/9 字节 404）为判据。
 */

import fs from 'node:fs';

const HOST = 'https://www.filzra.com';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const reg = JSON.parse(fs.readFileSync('./kyc/registry.json', 'utf8'));
const known = new Set(reg.map((t) => t.slug));

// 从 registry 里抽出现有国家代码
const cc = new Set();
for (const t of reg) {
  const m = /^([a-z]{2})-(passport|dl|id)/.exec(t.slug);
  if (m) cc.add(m[1]);
}
// 补齐 ISO 3166-1 常用代码（只要两位小写）
const EXTRA_CC = ['af','al','dz','ao','ar','am','az','bs','bh','bd','bb','by','be','bz','bo','ba','bw','br','bn','bg','bf','bi','kh','cm','ca','cv','cf','td','cl','cn','co','km','cg','cr','ci','hr','cu','cy','cz','dk','dj','dm','do','ec','eg','sv','gq','er','ee','sz','et','fj','fi','fr','ga','gm','ge','de','gh','gr','gd','gt','gn','gw','gy','ht','hn','hu','is','in','id','ir','iq','ie','il','it','jm','jp','jo','kz','ke','ki','kp','kr','kw','kg','la','lv','lb','ls','lr','ly','li','lt','lu','mg','mw','my','mv','ml','mt','mh','mr','mu','mx','fm','md','mc','mn','me','ma','mz','mm','na','nr','np','nl','nz','ni','ne','ng','mk','no','om','pk','pw','pa','pg','py','pe','ph','pl','pt','qa','ro','ru','rw','kn','lc','vc','ws','sm','st','sa','sn','rs','sc','sl','sg','sk','si','sb','so','za','ss','es','lk','sd','sr','se','ch','sy','tw','tj','tz','th','tl','tg','to','tt','tn','tr','tm','tv','ug','ua','ae','gb','us','uy','uz','vu','va','ve','vn','ye','zm','zw','hk','mo','ps','xk'];
for (const c of EXTRA_CC) cc.add(c);

const TYPES = ['passport', 'dl', 'id'];

// 额外派生名
const EXTRA_SLUGS = [
  'nins-ng', 'ng-nin', 'ng-nins', 'nins', 'nin',
  'us-diplomatic-passport', 'cn-diplomatic-passport', 'ng-diplomatic-passport',
  'un-laissez-passer', 'eu-passport', 'ecowas-id',
  'ng-id', 'ng-drivers-licence', 'ng-dl-v2', 'ng-passport-v2',
  'us-id', 'gb-id', 'ae-id',
];

const candidates = [];
for (const c of cc) for (const t of TYPES) candidates.push(`${c}-${t}`);
for (const s of EXTRA_SLUGS) candidates.push(s);

fs.mkdirSync('./hidden_probe', { recursive: true });
let probe = 0, hit = 0;
const found = [];

for (const slug of candidates) {
  if (known.has(slug)) continue;
  const url = `${HOST}/kyc/templates/${slug}/layout.json`;
  let res;
  try {
    const r = await fetch(url, { headers: { 'User-Agent': UA }, redirect: 'manual' });
    const txt = await r.text();
    res = { status: r.status, len: txt.length, body: txt.slice(0, 200) };
  } catch (e) {
    continue;
  }
  probe++;
  if (res.status === 200 && res.len > 50 && res.body.trim().startsWith('{')) {
    hit++;
    found.push({ slug, layout: res.len });
    console.log('HIT', slug, res.len);
  }
  if (probe % 60 === 0) console.log(`... ${probe}/${candidates.length} hit=${hit}`);
  await sleep(120);
}

fs.writeFileSync('./hidden_probe/found.json', JSON.stringify(found, null, 2));
console.log(`probes=${probe} hits=${hit}`);
console.log('已知模板:', known.size, '本次新增:', hit);
