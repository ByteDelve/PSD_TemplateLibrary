#!/usr/bin/env python3
"""roposh_one.py —— 单独重试一个失败链接，打印完整错误"""
import json
import os
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    d = json.load(open("zero_roposh_links.json"))
    done = {f[:-3] for f in os.listdir("zero_roposh/_done")}
    targets = []
    for k, v in d.items():
        if not v.get("link"):
            continue
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in v["name"])[:90]
        if safe in done:
            continue
        targets.append((k, v))
    print(f"失败待重试 {len(targets)}")

    for k, v in targets[:2]:
        print(f"\n=== {k} {v['name'][:50]}")
        for mode in ["proxy", "direct"]:
            try:
                s = (curl_cffi.Session(proxy=PROXY, impersonate="chrome") if mode == "proxy"
                     else curl_cffi.Session(impersonate="chrome"))
                t = time.time()
                r = s.get(v["link"], timeout=180, allow_redirects=True)
                print(f"  {mode}: {r.status_code} {len(r.content)}B "
                      f"{round(time.time()-t,1)}s ct={r.headers.get('content-type','')[:30]}")
                if r.status_code == 200 and len(r.content) > 10000:
                    print("  ★ 可下载")
                    return
            except Exception as e:
                print(f"  {mode}: ERR {type(e).__name__} {str(e)[:100]}")


if __name__ == "__main__":
    main()