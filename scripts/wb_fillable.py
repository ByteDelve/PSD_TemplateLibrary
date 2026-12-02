#!/usr/bin/env python3
"""wb_fillable.py —— 查 Wayback 是否存有已失效的 fillabledocs.net 文件"""
import json
import os
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://roposh.com"


def fetch(s, url, tries=3, **kw):
    for i in range(tries):
        try:
            return s.get(url, timeout=90, **kw)
        except Exception:
            time.sleep(5)
    return None


def main():
    d = json.load(open("zero_roposh_links.json"))
    done = {f[:-3] for f in os.listdir("zero_roposh/_done")}
    failed = []
    for k, v in d.items():
        if not v.get("link"):
            continue
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in v["name"])[:90]
        if safe in done:
            continue
        failed.append((k, v))
    print(f"失效 {len(failed)} 个")

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    hit = 0
    for k, v in failed[:10]:
        # 1. 拿真正的 fillabledocs 路径
        r = fetch(s, v["link"], allow_redirects=False)
        loc = (r.headers.get("location") or "") if r else ""
        if not loc:
            print(f"  {k} 无重定向"); continue
        m = re.search(r"fillabledocs\.net(/wp-content/uploads/[^?\s]+)", loc)
        if not m:
            print(f"  {k} 路径不匹配: {loc[:70]}"); continue
        path = m.group(1)
        # 2. 查 wayback
        api = (f"http://archive.org/wayback/available?url="
               f"fillabledocs.net{path}")
        rr = fetch(s, api)
        if rr and rr.status_code == 200:
            try:
                j = rr.json()
                snap = j.get("archived_snapshots", {}).get("closest")
                if snap and snap.get("available"):
                    print(f"  ✓ {k} 有快照 {snap.get('timestamp')} -> {snap.get('url')[:80]}")
                    hit += 1
                else:
                    print(f"  ✗ {k} 无快照")
            except Exception:
                print(f"  {k} 解析失败")
        time.sleep(1.5)

    print(f"\n可用快照 {hit} 个")


if __name__ == "__main__":
    main()