#!/usr/bin/env python3
"""
wc_uploads_probe.py —— 检查 WooCommerce 下载目录是否可直访

WooCommerce 把可下载商品的文件放在：
    wp-content/uploads/woocommerce_uploads/YYYY/MM/filename.psd

官方要求用 .htaccess / nginx 规则禁止直接访问，但大量站点漏配。
一旦漏配，只要知道文件名就能绕过整个付费流程。
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = [
    "https://allpsdtemplates.com",
    "https://roposh.com",
    "https://mr-verify.net",
    "https://mytempl.cc",
    "https://katempl.cc",
    "https://gotempl.cc",
    "https://pretempl.cc",
    "https://idprolab.com",
    "https://quickedit.is",
]

PATHS = [
    "/wp-content/uploads/woocommerce_uploads/",
    "/wp-content/uploads/woocommerce_uploads/2023/08/",
    "/wp-content/uploads/woocommerce_uploads/2024/01/",
    "/wp-content/plugins/woocommerce/readme.txt",
]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}
    for base in SITES:
        print(f"\n=== {base}")
        rec = {}
        for p in PATHS:
            try:
                r = s.get(base + p, timeout=40, allow_redirects=False)
                body = (r.text or "")[:160].replace("\n", " ")
                print(f"  {p[-46:]:48s} -> {r.status_code} {body[:80]}")
                rec[p] = {"status": r.status_code, "head": body[:120]}
            except Exception as e:
                print(f"  {p[-46:]:48s} -> ERR {type(e).__name__}")
                rec[p] = {"status": -1}
            time.sleep(0.4)
        out[base] = rec
        time.sleep(1)
    json.dump(out, open("wc_uploads_probe.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()