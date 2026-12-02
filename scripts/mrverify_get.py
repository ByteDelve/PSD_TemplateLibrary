#!/usr/bin/env python3
"""mrverify_get.py —— $0 下单后取下载链接"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"
ORDER_KEY = "wc_order_O8iVyWKkGsFmu"
ORDER_ID = "203260"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    urls = [
        f"{BASE}/checkout/order-received/{ORDER_ID}/?key={ORDER_KEY}",
        f"{BASE}/?page_id=9&order-received={ORDER_ID}&key={ORDER_KEY}",
    ]
    for u in urls:
        print(f"\n### {u[:80]}")
        try:
            r = s.get(u, timeout=60)
            print(f"  {r.status_code} len={len(r.text)}")
            h = r.text
            dls = sorted(set(re.findall(
                r'href="([^"]*(?:download_file|\.zip|\.psd|get-download)[^"]*)"', h, re.I)))
            print(f"  下载链接 {len(dls)}:")
            for d in dls[:10]:
                print("    ", d[:150].replace("&amp;", "&"))
            if dls:
                return
            for pat in ["download_file", "woocommerce-order-downloads"]:
                print(f"  '{pat}' -> {len(re.findall(pat, h, re.I))}")
        except Exception as e:
            print("  ERR", type(e).__name__)


if __name__ == "__main__":
    main()