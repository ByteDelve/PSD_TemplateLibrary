#!/usr/bin/env python3
"""
free_catalog.py —— 枚举 product_cat=free 全分类

WooCommerce 支持 ?product_cat=free 分页，以及 REST 的 product_cat 过滤：
  /wp-json/wc/store/products?product_cat=<id|slug>&per_page=100&page=N
"""
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://mytempl.cc", "https://katempl.cc", "https://www.shotempl.pro"]


def slow(s, url, tries=5):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 429:
                time.sleep(6 + i * 8); continue
            return r
        except Exception:
            time.sleep(4)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    result = {}

    for base in SITES:
        print(f"\n{'=' * 70}\n{base}")

        # 1) 找 free 分类的 id
        r = slow(s, f"{base}/wp-json/wc/store/products/categories?per_page=100")
        cat_id = None
        if r and r.status_code == 200:
            cats = r.json()
            print(f"  分类 {len(cats)} 个")
            for c in cats:
                if "free" in c["slug"].lower() or "免费" in c.get("name", ""):
                    cat_id = c["id"]
                    print(f"  ★ free 分类: id={c['id']} slug={c['slug']} "
                          f"count={c.get('count')}")
                    break
            if not cat_id:
                print("  未找到 free 分类，列出前 15 个 slug：")
                print("   ", [c["slug"] for c in cats[:15]])

        # 2) 按分类枚举
        items = []
        if cat_id:
            page = 1
            while page <= 60:
                url = (f"{base}/wp-json/wc/store/products?product_cat={cat_id}"
                       f"&per_page=100&page={page}")
                rr = slow(s, url)
                if not rr or rr.status_code != 200:
                    break
                batch = rr.json()
                if not batch:
                    break
                items += batch
                print(f"    page {page}: +{len(batch)} 累计 {len(items)}")
                if len(batch) < 100:
                    break
                page += 1
                time.sleep(1.2)

        result[base] = [{"id": x["id"], "name": x["name"], "slug": x["slug"],
                         "price": x["prices"]["price"]} for x in items]
        print(f"  合计 {len(items)} 个免费产品")

    Path("free_catalog.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in result.items():
        print(f"{k:32s} {len(v):>5} 个")


if __name__ == "__main__":
    main()