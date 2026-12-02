#!/usr/bin/env python3
"""
resolve_dl.py —— 解析 free_all.json 里的 764 个免费项 → Dropbox 直链 → 下载

分阶段：
  resolve : HEAD 拿 location，写入 free_resolved.json（可断点续跑）
  download: 按直链下载到 psd_pool2/，解压后统计 PSD
"""

import argparse
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./psd_pool2")
RESOLVED = Path("free_resolved.json")


def sess():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def resolve(s, host, pid):
    base = host if host.startswith("http") else "https://" + host
    url = f"{base}?download_free_product={pid}"
    try:
        r = s.head(url, timeout=35, allow_redirects=False)
        loc = r.headers.get("location") or ""
        if not loc:
            r = s.get(url, timeout=35, allow_redirects=False)
            loc = r.headers.get("location") or ""
        return loc
    except Exception:
        return ""


def stage_resolve(items):
    data = {}
    if RESOLVED.exists():
        data = json.loads(RESOLVED.read_text(encoding="utf-8"))
    s = sess()
    todo = [(k, v) for k, v in items.items() if k not in data]
    print(f"待解析 {len(todo)} / {len(items)}")
    for i, (k, page) in enumerate(todo, 1):
        host, pid = k.split(":", 1)
        loc = resolve(s, host, pid)
        m = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
        data[k] = {"page": page, "url": loc, "file": m.group(1) if m else ""}
        if i % 25 == 0 or loc:
            print(f"  {i:4d}/{len(todo)}  {k:30s} {'OK ' + data[k]['file'][:50] if loc else '-'}")
        if i % 50 == 0:
            RESOLVED.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(0.15)
    RESOLVED.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = sum(1 for v in data.values() if v["url"])
    print(f"\n解析完成：{len(data)} 项，有直链 {ok} 项")


def stage_download(only=""):
    data = json.loads(RESOLVED.read_text(encoding="utf-8"))
    todo = [(k, v) for k, v in data.items() if v["url"]]
    if only:
        todo = [(k, v) for k, v in todo if only.lower() in (v["file"] + v["url"]).lower()]
    OUT.mkdir(exist_ok=True)
    print(f"待下载 {len(todo)} 项")
    s = sess()
    ok = fail = 0
    for i, (k, v) in enumerate(todo, 1):
        safe = re.sub(r"[^\w.\-]+", "_", f"{k.replace(':', '_')}_{v['file'] or 'pkg.zip'}")[:120]
        dest = OUT / safe
        if dest.exists() and dest.stat().st_size > 2000:
            ok += 1
            continue
        done = False
        for attempt in range(3):
            try:
                r = s.get(v["url"], timeout=300, allow_redirects=True)
                if r.status_code >= 400 or len(r.content) < 2000:
                    raise RuntimeError(f"{r.status_code}/{len(r.content)}")
                dest.write_bytes(r.content)
                note = ""
                if safe.lower().endswith(".zip"):
                    try:
                        with zipfile.ZipFile(dest) as z:
                            psd = [x for x in z.namelist() if x.lower().endswith(".psd")]
                            z.extractall(OUT / dest.stem)
                            if psd:
                                note = f" ★{len(psd)}PSD"
                    except Exception:
                        pass
                print(f"  {i:4d} OK {len(r.content)//1024:>7}KB {safe[:58]}{note}")
                ok += 1
                done = True
                break
            except Exception as e:
                if attempt == 2:
                    print(f"  {i:4d} FAIL {type(e).__name__} {safe[:55]}")
                else:
                    time.sleep(2)
        if not done:
            fail += 1
    print(f"\n完成 ok={ok} fail={fail} -> {OUT}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["resolve", "download"])
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    items = json.loads(Path("free_all.json").read_text(encoding="utf-8"))
    if args.stage == "resolve":
        stage_resolve(items)
    else:
        stage_download(args.only)


if __name__ == "__main__":
    main()