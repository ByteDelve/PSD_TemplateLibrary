/**
 * measure_real.mjs —— 用真实用户数据量字段宽度，标出会溢出的字段，并给出建议 maxWidth
 * 用法: node measure_real.mjs "ADEBAYO CHUKWUEMEKA" "UMUAHIA VILLAGE, ABIA STATE NIGERIA"
 */
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync } from 'node:child_process';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const dir = './kyc';
const reg = JSON.parse(fs.readFileSync(path.join(dir, 'registry.json'), 'utf8'));

// 每个字段试几组「真实最长」样本
const PROBES = {
  sur: ['CHUKWUEMEKA', 'NGOZI-OBIANYA'],
  giv: ['OLUWASEUN AYODEJI', 'CHUKWUEMEKA ELIZABETH'],
  fullName: ['ADEBAYO CHUKWUEMEKA OLUWASELE', 'OLUWASEUN ADEBAYO CHUKWUEMEKA'],
  address: ['UMUAHIA VILLAGE ABIA STATE NIGERIA', 'NO 12 ADEMOLA ADETOKUNBO CRESCENT WUSE II'],
  bp: ['UMUAHIA, ABIA STATE', 'PORT HARCOURT RIVERS'],
  bp2: ['UMUAHIA, ABIA STATE', 'PORT HARCOURT RIVERS'],
  birthplace: ['UMUAHIA, ABIA STATE', 'PORT HARCOURT'],
  passportNo: ['A1234567890', 'NG49201836'],
  pno: ['A1234567890', 'NG49201836'],
  idno: ['123456789012345', 'NGA12345678901'],
  cardSerial: ['NG-DL-2022-0012345', '1234567890'],
  issueDate: ['03-03-2022', '15 JUN 2022'],
  iss: ['03-03-2022', '15 JUN 2022'],
  expiryDate: ['15-08-2027', '15 JUN 2032'],
  exp: ['15-08-2027', '15 JUN 2032'],
  dob: ['15-08-1990', '12 APR 1990'],
  mrz1: ['P<NGAADEBAYO<<CHUKWUEMEKA<<<<<<<<<<<<<<<<<<<<', 'P<NGAANDERSON<<ALEXANDER<<<<<<<<<<<<<<<<<<<<<<'],
  mrz2: ['A1234567890NGA9008154M2708154<<<<<<<<<<<<<<<6', 'NG49201836NGA9004126M3206157<<<<<<<<<<<<<<<0'],
};

const jobs = reg.map(t => {
  const L = JSON.parse(fs.readFileSync(path.join(dir, `${t.slug}-layout.json`), 'utf8'));
  return { slug: t.slug, W: L.width, H: L.height, fields: L.fields || {} };
});

const html = `<!doctype html><meta charset="utf-8">
<style>
@font-face{font-family:'CourierLocal';src:url('./fonts/cour_clean.ttf')}
@font-face{font-family:'OCRBReal';src:url('./fonts/OCR-b-clean.ttf')}
@font-face{font-family:'SimSunReal';src:url('./fonts/simsun_clean.ttf')}
@font-face{font-family:'XingkaiSig';src:url('./fonts/STXINGKA.TTF')}
</style><script>
const JOBS=${JSON.stringify(jobs)}, PROBES=${JSON.stringify(PROBES)};
(async()=>{
  await document.fonts.ready;
  const c=document.createElement('canvas').getContext('2d');
  const out={};
  for(const j of JOBS){
    for(const [k,f] of Object.entries(j.fields)){
      if(!f||f.x==null) continue;
      const probes=PROBES[k]; if(!probes) continue;
      c.font=f.font||'16px sans-serif';
      try{ if(f.letterSpacing) c.letterSpacing=f.letterSpacing; }catch(e){}
      const space=Math.max(0, j.W-f.x-8);
      let worst=0, worstT='';
      for(const t of probes){ const w=c.measureText(t).width; if(w>worst){worst=w;worstT=t;} }
      const fill=space?Math.round(worst/space*100):0;
      if(fill>70) (out[j.slug]=out[j.slug]||{W:j.W,over:[]}).over.push({k,text:worstT,width:Math.round(worst),space,fill});
    }
  }
  document.title='DONE'+JSON.stringify(out);
})();
</script>`;
const tmp = path.join(os.tmpdir(), `mr-${Date.now()}.html`);
fs.writeFileSync(tmp, html, 'utf8');
const r = spawnSync(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--allow-file-access-from-files',
  '--virtual-time-budget=30000', '--dump-dom', 'file:///' + tmp.replace(/\\/g, '/')],
  { encoding: 'utf8', maxBuffer: 512 * 1024 * 1024, cwd: path.resolve(dir) });
const m = (r.stdout || '').match(/DONE(\{.*\})/s);
if (!m) { console.error('fail', (r.stderr || '').slice(0, 400)); process.exit(1); }
const res = JSON.parse(m[1]);
fs.writeFileSync('./measure_real.json', JSON.stringify(res, null, 2));
let n = 0;
for (const [slug, v] of Object.entries(res)) {
  n++;
  console.log(`\n## ${slug} (W=${v.W})`);
  for (const o of v.over) console.log(`  ${o.k.padEnd(12)} "${o.text}"  ${o.width}px / ${o.space}px  ${o.fill}%`);
}
console.log(`\n溢出模板数: ${n} / ${reg.length}  -> ./measure_real.json`);
