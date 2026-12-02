#!/usr/bin/env python3
"""
fetch_all.py —— 用缓存的 URnetwork 凭据把 free_list.json 里所有直链拉完

要点：
  · 凭据可长期复用（socks5h://TOKEN:x@crisp.bringyour.com:PORT），不必重建网络
  · 429 是「创建账号」限流，复用已有凭据不受影响
  · SSL reset 用同一凭据重试 3 次，仍失败再考虑换节点

用法：
  python fetch_all.py                    # 全量
  python fetch_all.py --only psd         # 只要 URL/文件名含 psd 的
  python fetch_all.py --min-kb 5000      # 只看大包
"""

import argparse
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

OUT = Path("./psd_pool")
CACHE = Path("proxies.json")
DEFAULT_PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
                 ":x@crisp.bringyour.com:7171")


def load_proxies():
    if CACHE.exists():
        try:
            data = json.loads(CACHE.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return [p["socks_url"] for p in data if p.get("socks_url")]
        except Exception:
            pass
    return [DEFAULT_PROXY]


def save_proxies(urls):
    CACHE.write_text(json.dumps([{"socks_url": u} for u in urls], indent=2), encoding="utf-8")


def download(url, dest, proxies, attempts=3):
    last = None
    for i in range(attempts):
        proxy = proxies[i % len(proxies)]
        try:
            s = curl_cffi.Session(proxy=proxy, impersonate="chrome")
            r = s.get(url, timeout=240, allow_redirects=True)
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}")
            if len(r.content) < 2000:
                raise RuntimeError(f"payload too small ({len(r.content)}B)")
            dest.write_bytes(r.content)
            return len(r.content)
        except Exception as e:
            last = e
            time.sleep(2 + i * 3)
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--min-kb", type=int, default=0)
    args = ap.parse_args()

    tasks = json.loads(Path("free_list.json").read_text(encoding="utf-8"))
    proxies = load_proxies()
    OUT.mkdir(exist_ok=True)

    pending = []
    for t in tasks:
        if not t.get("url"):
            continue
        if args.only and args.only.lower() not in (t.get("file", "") + t["url"]).lower():
            continue
        safe = re.sub(r"[^\w.\-]+", "_", f"{t['site']}_{t['pid']}_{t['file'] or 'pkg.zip'}")[:120]
        dest = OUT / safe
        if dest.exists() and dest.stat().st_size > 2000:
            continue
        pending.append((t, safe, dest))

    print(f"待下载 {len(pending)} 项（清单 {len(tasks)}，直链 {sum(1 for x in tasks if x.get('url'))}）")

    ok = fail = 0
    for t, safe, dest in pending:
        print(f"[·] {safe[:70]}", end="  ", flush=True)
        try:
            size = download(t["url"], dest, proxies)
            ok += 1
            note = ""
            if safe.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(dest) as z:
                        psd = [x for x in z.namelist() if x.lower().endswith(".psd")]
                        z.extractall(OUT / dest.stem)
                        if psd:
                            note = f" ★{len(psd)}PSD {psd[0][:44]}"
                except Exception:
                    pass
            print(f"OK {size // 1024}KB{note}")
        except Exception as e:
            fail += 1
            print(f"FAIL {type(e).__name__}: {str(e)[:70]}")

    print(f"\n完成 ok={ok} fail={fail}")


if __name__ == "__main__":
    main()