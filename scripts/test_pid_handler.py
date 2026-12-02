#!/usr/bin/env python3
"""test_pid_handler.py —— 验证产品 id 能否走 download_free_product"""
import json
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def slow(s, url, tries=4):
    for i in range(tries):
        try:
            r = s.get(url, timeout=50, allow_redirects=False)
            if r.status_code == 429:
                time.sleep(6 + i * 6); continue
            return r
        except Exception:
            time.sleep(3)
    return None


def main():
    ids = json.loads(open("free_ids.json").read())
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    for base, arr in ids.items():
        if not arr:
            continue
        print(f"\n=== {base}  样本 {len(arr)}")
        hit = 0
        for pid in arr[:8]:
            r = slow(s, f"{base}/?download_free_product={pid}")
            loc = (r.headers.get("location") or "") if r else ""
            print(f"  {pid:>7} [{getattr(r,'status_code','ERR')}] {'OK' if loc else '-'} {loc[:80]}")
            if loc:
                hit += 1
            time.sleep(1)
        print(f"  命中 {hit}/8")


if __name__ == "__main__":
    main()