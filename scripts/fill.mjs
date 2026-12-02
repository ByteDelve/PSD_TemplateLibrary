// fill.mjs —— 按 layout.sampleData 的短键回填 layout.fields 的长键，出可渲染的 layout
// 用法: node fill.mjs <slug> [assetDir] [outDir] [sampleIndex]
import fs from 'node:fs';
import path from 'node:path';

const MAP = {
  sur: ['surname', 'surnameOnly'],
  giv: ['givenName', 'givenNameOnly'],
  pno: ['passportNo'],
  idno: ['idNo', 'personalNo'],
  dob: ['dob'],
  iss: ['issueDate', 'iss', 'issue'],
  exp: ['expiryDate', 'exp'],
  bp: ['birthplace'],
  sex: ['sex'],
  cn: ['cnName'],
};
const MRZ_ALPHABET = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';
function pad(s, n) { return (s + '<'.repeat(n)).slice(0, n).toUpperCase().replace(/ /g, '<'); }
function mrzCheck(s) {
  const w = [7, 3, 1];
  let c = 0;
  [...s.toUpperCase()].forEach((ch, i) => {
    const v = ch === '<' ? 0 : /[0-9]/.test(ch) ? +ch : MRZ_ALPHABET.indexOf(ch);
    c += (v < 0 ? 0 : v) * w[i % 3];
  });
  return c % 10;
}
const ymd = (d) => String(d || '').replace(/[^0-9A-Z]/gi, ' ').match(/(\d{2})\s+([A-Z]{3})\s+(\d{4})/);
const MON = { JAN: '01', FEB: '02', MAR: '03', APR: '04', MAY: '05', JUN: '06', JUL: '07', AUG: '08', SEP: '09', OCT: '10', NOV: '11', DEC: '12' };
function mrzDate(d) { const m = ymd(d); return m ? m[3].slice(2) + MON[m[2]] + m[1] : '<<<<<<'; }

const [slug = 'ng-passport', assetDir = './kyc', outDir = './out', idx = '0'] = process.argv.slice(2);
const src = JSON.parse(fs.readFileSync(path.join(assetDir, `${slug}-layout.json`), 'utf8'));
const sample = (src.sampleData || [])[Number(idx)] || {};
const filled = Object.assign({}, sample);

// 护照三行 MRZ（TD3）
if (src.fields && src.fields.mrz1) {
  const sur = (sample.sur || '').toUpperCase(), giv = (sample.giv || '').toUpperCase();
  const name = (sur + '<<' + giv.replace(/ /g, '<')).slice(0, 39);
  filled.mrz1 = pad(`P<${(src.countryCode || 'NGA').slice(0, 3)}${name}`, 44);
  const docno = pad(sample.pno || '', 9);
  const dob = mrzDate(sample.dob), exp = mrzDate(sample.exp);
  const p1 = `${docno}${mrzCheck(docno)}${(src.countryCode || 'NGA').slice(0, 3)}${dob}${mrzCheck(dob)}${sample.sex === 'F' ? 'F' : 'M'}${exp}${mrzCheck(exp)}${pad('', 14)}${mrzCheck(pad('', 14))}`;
  filled.mrz2 = pad(p1, 44);
}
// 长键 → 短键回填
for (const [short, longs] of Object.entries(MAP)) {
  if (filled[short] == null) continue;
  for (const k of longs) if (src.fields && src.fields[k]) filled[k] = filled[short];
}
if (src.fields && src.fields.nationality && !filled.nationality) filled.nationality = src.nationality || 'NIGERIAN';
if (src.fields && src.fields.docType && !filled.docType) filled.docType = src.docType || 'P';
if (src.fields && src.fields.countryCode && !filled.countryCode) filled.countryCode = 'NGA';

fs.mkdirSync(outDir, { recursive: true });
const out = path.join(outDir, `${slug}-layout.filled.json`);
fs.writeFileSync(out, JSON.stringify(filled, null, 2));
console.log('filled ->', out);
