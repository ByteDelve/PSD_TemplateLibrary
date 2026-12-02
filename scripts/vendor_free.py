#!/usr/bin/env python3
"""vendor_free.py —— 查每个独立店是否有 $0 产品（可免费结账）"""
import json
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

STORES = ["https://quickedit.is", "https://documentsstudio.com",
          "https://psdhd.com", "https://idprolab.com"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in STORES:
        print(f"\n=== {base}")
        try:
            r = s.get(f"{base}/wp-json/wc/store/products?per_page=10"
                      f"&orderby=price&order=asc", timeout=45)
            if r.status_code != 200:
                print("  ", r.status_code); continue
            items = r.json()
            zero = [x for x in items if x["prices"]["price"] in ("0", "0.00")]
            prices = [x["prices"]["price"] for x in items[:10]]
            print(f"  最低价样本: {prices[:8]}")
            print(f"  $0 产品数: {len(zero)}")
            for x in zero[:6]:
                print(f"     {x['id']} {x['name'][:52]}")
            # 是否可结账
            if zero:
                rr = s.get(f"{base}/wp-json/wc/store/cart", timeout=40)
                print(f"  cart API: {rr.status_code}")
        except Exception as e:
            print("  ERR", type(e).__name__)
        time.sleep(2)


if __name__ == "__main__":
    main()