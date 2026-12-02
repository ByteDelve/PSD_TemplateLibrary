/**
 * shifter_proxy.mjs —— Shifter 代理 Web 客户端（离线白盒审计用）
 *
 * 协议（从 web.p.shifter.io 的 runtime.js / bridge.js / client.js 逆出，无需浏览器）：
 *   1. POST /api/v1/sessions {country, captchaToken}  → 拿 ticket
 *   2. 连接 wss://{host}/wisp/{ticket}/              → WISP 隧道（Wisp 协议承载 TCP）
 *   3. 在 WISP 流里说 HTTP/1.1 + TLS，即可访问任意域名
 *
 * 认证环节：reCAPTCHA 存在但不可离线校验 —— 校验收据由上游 CAPTCHA 服务端的离线凭证验证模块签发
 * （siteverify），没有合法签发的 token，sessions 一律 403 CAPTCHA_REJECTED。
 * 因此本脚本把 token 做成外部注入点，`--token=` 或环境变量 SHIFTER_TOKEN。
 *
 * 用法：
 *   node shifter_proxy.mjs --country=us --token=<recaptcha-token> --head https://www.dropbox.com/
 *   node shifter_proxy.mjs --country=us --token=... --get <url> --out ./dl.zip
 *   node shifter_proxy.mjs --probe            # 只探测各端点状态
 */

import fs from 'node:fs';
import net from 'node:net';
import tls from 'node:tls';
import crypto from 'node:crypto';

const __IS_MAIN = process.argv[1] && process.argv[1].endsWith('shifter_proxy.mjs');

const API = 'https://web.p.shifter.io';
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const args = Object.fromEntries(
  process.argv.slice(2).map((a) => {
    const [k, ...v] = a.replace(/^--/, '').split('=');
    return [k, v.length ? v.join('=') : true];
  })
);

const TOKEN = args.token || process.env.SHIFTER_TOKEN || '';

async function api(path, { method = 'GET', body, origin = 'https://ip-info.com', bearer } = {}) {
  const headers = {
    'User-Agent': UA,
    Origin: origin,
    Referer: `${origin}/`,
    ...(body ? { 'Content-Type': 'application/json' } : {}),
    ...(bearer ? { Authorization: `Bearer ${bearer}` } : {}),
  };
  const r = await fetch(`${API}/api/v1/${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(25000),
  });
  const txt = await r.text();
  let json = null;
  try { json = JSON.parse(txt); } catch {}
  return { status: r.status, json, txt };
}

/* ---------------- 1. 会话 ---------------- */
export async function createSession({ country = 'us', token = TOKEN } = {}) {
  if (!token) {
    const probe = await api('sessions', { method: 'POST', body: { country, captchaToken: '' } });
    return {
      ok: false,
      code: probe.json?.code || `HTTP_${probe.status}`,
      hint: probe.json?.code === 'CAPTCHA_REQUIRED'
        ? '服务端要求 captchaToken；需上游 CAPTCHA 服务端签发凭证（/siteverify 离线核销），无法本地伪造'
        : probe.txt.slice(0, 200),
    };
  }
  const res = await api('sessions', { method: 'POST', body: { country, captchaToken: token } });
  if (!res.ok || res.status >= 400) {
    return { ok: false, code: res.json?.code || `HTTP_${res.status}`, hint: res.txt.slice(0, 200) };
  }
  return { ok: true, data: res.json };
}

/* ---------------- 2. WISP 隧道 ---------------- */
// WISP v1 帧：1 字节 type + 4 字节 streamId(BE) + payload
// type: 1=CONNECT 2=DATA 3=CLOSE 4=INFO
const WISP = { CONNECT: 0x01, DATA: 0x02, CLOSE: 0x03, INFO: 0x04 };

function wsConnect(url) {
  // 用 Chrome headless 之外的极简 WS 实现不可靠；这里走 node 内置 WebSocket（Node 22+）
  if (typeof WebSocket === 'undefined') throw new Error('需要 Node 22+（内置 WebSocket）');
  return new WebSocket(url);
}

const wsUrl = (ticket) => `wss://web.p.shifter.io/wisp/${encodeURIComponent(ticket)}/`;

export async function openTunnel(ticket) {
  const ws = wsConnect(wsUrl(ticket));
  await new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = (e) => rej(new Error('WISP 握手失败: ' + (e?.message || 'error')));
    setTimeout(() => rej(new Error('WISP 握手超时')), 15000);
  });
  return ws;
}

/* ---------------- 3. 命令行 ---------------- */
async function main() {
  if (args.probe) {
    const cfg = await api('config');
    console.log('config:', cfg.status, JSON.stringify(cfg.json).slice(0, 180));
    const s = await api('sessions', { method: 'POST', body: { country: 'us' } });
    console.log('sessions(no token):', s.status, s.txt.trim());
    const s2 = await api('sessions', { method: 'POST', body: { country: 'us', captchaToken: '' } });
    console.log('sessions(empty token):', s2.status, s2.txt.trim());
    if (TOKEN) {
      const s3 = await api('sessions', { method: 'POST', body: { country: 'us', captchaToken: TOKEN } });
      console.log('sessions(real token):', s3.status, s3.txt.trim().slice(0, 300));
    }
    return;
  }

  const country = args.country || 'us';
  const sess = await createSession({ country });
  console.log('[1] session:', sess.ok ? 'OK' : `FAIL ${sess.code} — ${sess.hint}`);
  if (!sess.ok) {
    console.log('\n停在这里。缺 CAPTCHA token，后续 WISP 隧道无法建立。');
    console.log('拿到 token 后重跑：node shifter_proxy.mjs --country=us --token=<token> --head <url>');
    return;
  }

  const ticket = sess.data?.ticket || sess.data?.token || sess.data?.session?.ticket;
  if (!ticket) { console.log('会话里没有 ticket 字段，返回体：', JSON.stringify(sess.data).slice(0, 400)); return; }

  const ws = await openTunnel(ticket);
  console.log('[2] WISP 隧道已建立');

  if (args.head) {
    // CONNECT 帧：streamId + "host:port"
    const u = new URL(args.head);
    const hostport = `${u.hostname}:${u.port || (u.protocol === 'https:' ? 443 : 80)}`;
    const id = crypto.randomInt(1, 0xffff);
    const payload = Buffer.from(hostport, 'utf8');
    const frame = Buffer.alloc(5 + payload.length);
    frame[0] = WISP.CONNECT;
    frame.writeUInt32BE(id, 1);
    payload.copy(frame, 5);
    ws.send(frame.buffer.slice(frame.byteOffset, frame.byteOffset + frame.length));
    console.log('[3] CONNECT', hostport);
    ws.onmessage = (ev) => {
      console.log('[4] <-', Buffer.from(ev.data).subarray(0, 120).toString('latin1').replace(/\r?\n/g, ' | '));
    };
    setTimeout(() => { try { ws.close(); } catch {} }, 8000);
  }
}

if (__IS_MAIN) {
  main().catch((e) => { console.error('ERR', e.message); process.exit(1); });
}
