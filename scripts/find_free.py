#!/usr/bin/env python3
"""
find_free.py —— 用 Store API 按价格升序找所有 $0 产品（真正的免费全集）

WooCommerce Store API 支持 orderby=price&order=asc，
免费产品的价格会排在前面，翻到价格 >0 为止即可。
"""
import json
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://mytempl.cc", "https://katempl.cc", "https://www.shotempl.pro"]


def fetch_slow(s, url, tries=4):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 429:
                time.sleep(5 + i * 5)
                continue
            return r
        except Exception:
            time.sleep(3)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}

    for base in SITES:
        print(f"\n{'=' * 66}\n{base}")
        free = []
        page = 1
        while page <= 40:
            url = (f"{base}/wp-json/wc/store/products?per_page=100&page={page}"
                   f"&orderby=price&order=asc")
            r = fetch_slow(s, url)
            if not r or r.status_code != 200:
                print(f"  page {page} -> {getattr(r, 'status_code', 'ERR')}")
                break
            items = r.json()
            if not items:
                break
            zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
            for x in items[:3]:
                print(f"    p{page}: ${x['prices']['price']:>5} {x['name'][:44]}")
            free += [{"id": x["id"], "name": x["name"], "slug": x["slug"],
                      "price": x["prices"]["price"]} for x in zero]
            if len(zero) < len(items):
                print(f"  page {page}: 出现非零价，停止（本页 {len(zero)} 个免费）")
                break
            page += 1
            time.sleep(1.5)

        out[base] = free
        print(f"  共找到 {len(free)} 个 $0 产品")

    Path("free_by_price.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(len(v) for v in out.values())
    print(f"\n合计 {total} 个免费产品")


if __name__ == "__main__":
    main()