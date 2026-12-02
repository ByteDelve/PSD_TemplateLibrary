#!/usr/bin/env python3
"""woo_rest.py —— 检查 WooCommerce 站点的 REST 暴露面"""
import json
import re
import sys
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://mytempl.cc", "https://katempl.cc", "https://www.shotempl.pro"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in SITES:
        print(f"\n{'=' * 70}\n{base}")
        try:
            r = s.get(base + "/wp-json/", timeout=45)
            if r.status_code != 200:
                print("  wp-json ->", r.status_code); continue
            j = r.json()
            routes = list(j.get("routes", {}).keys())
            interesting = [x for x in routes if re.search(
                r"(product|download|file|wc/|meta)", x)]
            print(f"  routes={len(routes)}, 相关 {len(interesting)}:")
            for x in interesting[:25]:
                print("     ", x)
            print("  namespaces:", ", ".join(j.get("namespaces", [])))
        except Exception as e:
            print("  ERR", type(e).__name__, str(e)[:90])

        # 试 /wp-json/wp/v2/product
        for ep in ["/wp-json/wp/v2/product?per_page=1",
                   "/wp-json/wp/v2/products?per_page=1",
                   "/wp-json/wc/store/products?per_page=1"]:
            try:
                r = s.get(base + ep, timeout=45)
                if r.status_code == 200:
                    t = r.text
                    print(f"  {ep} -> 200 len={len(t)}")
                    print("     ", t[:300])
            except Exception:
                pass


if __name__ == "__main__":
    main()