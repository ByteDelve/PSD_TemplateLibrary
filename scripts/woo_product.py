#!/usr/bin/env python3
"""woo_product.py —— 深挖 WooCommerce 产品元数据里的下载地址"""
import json
import re
import sys
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    base = "https://mytempl.cc"

    print("### 1) wp/v2/product 全字段")
    r = s.get(base + "/wp-json/wp/v2/product?per_page=2", timeout=45)
    arr = r.json()
    print("  条数:", len(arr))
    print("  字段:", sorted(arr[0].keys()))
    print("  meta:", json.dumps(arr[0].get("meta"), ensure_ascii=False)[:600])

    raw = json.dumps(arr, ensure_ascii=False)
    for pat in ["dropbox", "\\.psd", "\\.zip", "download", "file_url", "edd_"]:
        hits = re.findall(pat, raw, re.I)
        if hits:
            print(f"  '{pat}' 命中 {len(hits)}")

    print("\n### 2) wc/store/products 全字段")
    r2 = s.get(base + "/wp-json/wc/store/products?per_page=2", timeout=45)
    a2 = r2.json()
    print("  条数:", len(a2))
    print("  字段:", sorted(a2[0].keys()))
    for k in ["downloads", "is_downloadable", "prices", "meta"]:
        if k in a2[0]:
            print(f"  {k}:", json.dumps(a2[0][k], ensure_ascii=False)[:300])

    print("\n### 3) 总数")
    for ep in ["/wp-json/wp/v2/product?per_page=1",
               "/wp-json/wc/store/products?per_page=1"]:
        rr = s.get(base + ep, timeout=45)
        print(f"  {ep}  X-WP-Total={rr.headers.get('x-wp-total')}  "
              f"pages={rr.headers.get('x-wp-totalpages')}")


if __name__ == "__main__":
    main()