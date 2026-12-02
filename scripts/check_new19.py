#!/usr/bin/env python3
"""check_new19.py —— 检查新发现站点的目录规模与免费池"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["shoptempl.com", "extempl.cc", "extempl.com", "doctempl.cc",
         "doctempl.com", "faketempl.cc", "gotempl.pro", "shotempl.cc",
         "axtempl.pro", "axtempl.cc", "mytempl.com", "katempl.com",
         "datempl.com", "intempl.com"]


def slow(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=45)
            if r.status_code in (429, 520, 522, 503):
                time.sleep(10); continue
            return r
        except Exception:
            time.sleep(4)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}
    for h in SITES:
        base = f"https://{h}"
        print(f"\n=== {h}")
        total = None
        r = slow(s, f"{base}/wp-json/wc/store/products?per_page=1")
        if r and r.status_code == 200:
            total = r.headers.get("x-wp-total")

        freecnt = None
        r = slow(s, f"{base}/wp-json/wc/store/products/categories?per_page=100")
        if r and r.status_code == 200:
            try:
                for c in r.json():
                    if c["slug"] == "free":
                        freecnt = c["count"]; break
            except Exception:
                pass

        # 是否有 Turnstile
        gate = None
        r = slow(s, f"{base}/?product_cat=free")
        if r and r.status_code == 200:
            ids = set(re.findall(r"download_free_product=(\d+)", r.text))
            if ids:
                pid = sorted(ids)[0]
                rr = slow(s, f"{base}/?download_free_product={pid}")
                if rr:
                    if rr.status_code == 302:
                        gate = "open"
                    elif "turnstile" in rr.text.lower():
                        gate = "TURNSTILE"
                    else:
                        gate = f"other/{rr.status_code}"
        print(f"  产品总数={total} free分类={freecnt} 门禁={gate}")
        out[h] = {"total": total, "free": freecnt, "gate": gate}
        time.sleep(1.5)

    print("\n===== 汇总")
    for k, v in out.items():
        print(f"{k:18s} total={str(v['total']):>6} free={str(v['free']):>5} gate={v['gate']}")
    json.dump(out, open("new19.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()