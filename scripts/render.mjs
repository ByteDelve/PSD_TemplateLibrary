// render.mjs —— 生产渲染器（读 limit.json 自动限宽/折行/缩字号），本机 Chrome headless，零依赖
//
// 用法:
//   node render.mjs <slug> [assetDir] [outDir] [fieldsJson] [photo] [scale]
//   node render.mjs all    .\kyc      .\final   ""              ""     3
//
// 例:
//   node render.mjs dl-nigeria .\kyc .\out '{"fullName":"ADEBAYO CHUKWUEMEKA","address":"NO 12 ADEMOLA ADETOKUNBO CRESCENT"}' .\me.jpg 3
//   node render.mjs all .\kyc .\final "" "" 3

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CHROME = process.env.CHROME_PATH || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const [slugArg = 'dl-nigeria', assetDirRel = 'kyc', outDirRel = 'out',
  fieldsJson = '{}', photoPathArg = '', scaleArg = '1'] =
  process.argv.slice(2).map((a, i) => (i >= 1 && i <= 2 ? a : a));
const assetDir = path.resolve(ROOT, assetDirRel);
const outDir = path.resolve(ROOT, outDirRel);
const photoPath = photoPathArg ? path.resolve(ROOT, photoPathArg) : '';

const scale = Math.max(1, Math.min(6, parseFloat(scaleArg) || 1));
const limitPath = path.join(ROOT, 'scripts', 'limit.json');
const LIMIT = fs.existsSync(limitPath) ? JSON.parse(fs.readFileSync(limitPath, 'utf8')) : {};
const reg = JSON.parse(fs.readFileSync(path.join(assetDir, 'registry.json'), 'utf8'));
const list = slugArg === 'all' ? reg : [{ slug: slugArg }];
const b64 = (p) => (fs.existsSync(p) ? fs.readFileSync(p).toString('base64') : null);
const mime = (p) => (/\.jpe?g$/i.test(p) ? 'image/jpeg' : 'image/png');

const photo = photoPath ? b64(photoPath) : null;
const photoMime = mime(photoPath || 'x.png');
const userData = slugArg === 'all' ? {} : JSON.parse(fieldsJson || '{}');

fs.mkdirSync(outDir, { recursive: true });
let ok = 0, fail = 0;

for (const t of list) {
  const slug = t.slug;
  const layoutPath = path.join(assetDir, `${slug}-layout.json`);
  if (!fs.existsSync(layoutPath)) { console.error('skip (no layout):', slug); fail++; continue; }

  const layout = JSON.parse(fs.readFileSync(layoutPath, 'utf8'));
  const sample = Object.assign({}, (layout.sampleData || [])[0] || {}, userData);
  const base = b64(path.join(assetDir, `${slug}-base.png`));
  const overlay = b64(path.join(assetDir, `${slug}-overlay.png`));
  const lim = LIMIT[slug] || {};

  const html = `<!doctype html><meta charset="utf-8">
<style>
@font-face{font-family:'CourierLocal';src:url('${path.resolve(ROOT, 'fonts/cour_clean.ttf').replace(/\\/g, '/')}')}
@font-face{font-family:'OCRBReal';src:url('${path.resolve(ROOT, 'fonts/OCR-b-clean.ttf').replace(/\\/g, '/')}')}
@font-face{font-family:'SimSunReal';src:url('${path.resolve(ROOT, 'fonts/simsun_clean.ttf').replace(/\\/g, '/')}')}
@font-face{font-family:'XingkaiSig';src:url('${path.resolve(ROOT, 'fonts/STXINGKA.TTF').replace(/\\/g, '/')}')}
</style><canvas id="c"></canvas><script>
const D=${JSON.stringify({ W: layout.width, H: layout.height, photo: layout.photo, fields: layout.fields, sample, lim })};
const S=${scale};
const base=${JSON.stringify(base)}, overlay=${JSON.stringify(overlay)}, photo=${JSON.stringify(photo)};
const load=(s,m)=>new Promise((res,rej)=>{const i=new Image();i.onload=()=>res(i);i.onerror=rej;i.src='data:'+m+';base64,'+s});
(async()=>{
  await document.fonts.ready;
  const cv=document.getElementById('c'); cv.width=D.W*S; cv.height=D.H*S;
  const ctx=cv.getContext('2d'); ctx.setTransform(S,0,0,S,0,0);
  ctx.fillStyle='#fff'; ctx.fillRect(0,0,D.W,D.H);
  if(base) ctx.drawImage(await load(base,'image/png'),0,0,D.W,D.H);
  if(D.photo && photo){ const {x,y,w,h}=D.photo;
    const im=await load(photo,'${photoMime}');
    ctx.save(); ctx.beginPath(); ctx.rect(x,y,w,h); ctx.clip();
    const sc=Math.max(w/im.width,h/im.height), dw=im.width*sc, dh=im.height*sc;
    ctx.drawImage(im,x+(w-dw)/2,y+(h-dh)/2,dw,dh); ctx.restore(); }
  for(const [k,f] of Object.entries(D.fields||{})){
    if(!f||f.x==null||f.hidden) continue;
    const t=D.sample[k]!=null?String(D.sample[k]):''; if(!t) continue;
    const F=Object.assign({},f,D.lim[k]||{});
    ctx.save(); ctx.fillStyle=F.color||'#1b1b1b'; ctx.font=F.font||'16px sans-serif';
    try{ if(F.letterSpacing) ctx.letterSpacing=F.letterSpacing }catch(e){}
    const avail=(F.maxWidth>0)?F.maxWidth:Math.max(10,D.W-F.x-8);
    const shrink=str=>{ const tw=ctx.measureText(str).width; if(tw<=avail) return;
      const m=/([\\d.]+)px/.exec(F.font||''); const bs=m?parseFloat(m[1]):16;
      ctx.font=(F.font||'').replace(/[\\d.]+px/,Math.max(6,bs*(avail/tw)).toFixed(2)+'px');
      if(F.letterSpacing){const ls=parseFloat(F.letterSpacing)||0;try{ctx.letterSpacing=(ls*(avail/tw)).toFixed(2)+'px'}catch(e){}} };
    if(F.maxCharsPerLine||F.lineHeight){
      const cpl=F.maxCharsPerLine||30, lh=F.lineHeight||20;
      const maxLines=F.maxLines||Math.floor((D.H-F.y-6)/lh);
      const words=t.split(/\\s+/), lines=[]; let cur='';
      for(const w of words){const tt=cur?cur+' '+w:w; if(tt.length>cpl&&cur){lines.push(cur);cur=w}else cur=tt}
      if(cur) lines.push(cur);
      if(lines.length>maxLines){ const m=/([\\d.]+)px/.exec(F.font||''); const bs=m?parseFloat(m[1]):14;
        const k2=Math.max(0.6,maxLines/lines.length);
        ctx.font=(F.font||'').replace(/[\\d.]+px/,(bs*k2).toFixed(2)+'px'); }
      lines.slice(0,maxLines).forEach((ln,i)=>{ if(F.y+i*lh>D.H-4) return; shrink(ln); ctx.fillText(ln,F.x,F.y+i*lh) });
    } else {
      shrink(t);
      if(F.rotation){ctx.translate(F.x,F.y);ctx.rotate(F.rotation*Math.PI/180);ctx.fillText(t,0,0)}
      else ctx.fillText(t,F.x,F.y);
    }
    ctx.restore();
  }
  if(overlay){ ctx.save(); ctx.globalAlpha=0.5; try{ ctx.drawImage(await load(overlay,'image/png'),0,0,D.W,D.H) }catch(e){} ctx.restore(); }
  document.title='DONE:'+cv.toDataURL('image/png');
})();
</script>`;

  const tmp = path.join(os.tmpdir(), `render-${slug}-${Date.now()}.html`);
  fs.writeFileSync(tmp, html, 'utf8');
  const r = spawnSync(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--allow-file-access-from-files', '--virtual-time-budget=20000', '--dump-dom', tmp],
    { encoding: 'utf8', maxBuffer: 400 * 1024 * 1024 });

  const outTxt = r.stdout || '';
  const at = outTxt.indexOf('base64,');
  let payload = '';
  if (at >= 0) {
    const end = outTxt.indexOf('"', at);
    payload = outTxt.slice(at + 7, end > 0 ? end : undefined).replace(/[^A-Za-z0-9+/=]/g, '');
  }
  if (payload.length < 1000) { console.error('FAIL', slug, (r.stderr || '').slice(0, 200)); fail++; continue; }
  const out = path.join(outDir, `${slug}${scale > 1 ? '@' + scale + 'x' : ''}.png`);
  fs.writeFileSync(out, Buffer.from(payload, 'base64'));
  ok++;
  if (list.length <= 5) console.log('rendered ->', out, fs.statSync(out).size, 'bytes');
  try { fs.unlinkSync(tmp); } catch {}
}
console.log(`done: ok=${ok} fail=${fail} scale=${scale}x`);
