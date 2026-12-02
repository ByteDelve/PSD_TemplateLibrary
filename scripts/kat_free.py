#!/usr/bin/env python3
"""kat_free.py —— 专门枚举 katempl 的免费分类（它首页 0 个 product_cat=free 产品，需换路径）"""
import json
import re
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://katempl.cc"


def slow(s, url, tries=5):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code in (429, 522, 520):
                time.sleep(10 + i * 10); continue
            return r
        except Exception:
            time.sleep(5)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### 分类清单")
    r = slow(s, f"{BASE}/wp-json/wc/store/products/categories?per_page=100")
    cats = r.json() if r and r.status_code == 200 else []
    print(f"  {len(cats)} 个分类")
    free_cats = [c for c in cats if "free" in c["slug"].lower()]
    print("  free 相关:", [(c["id"], c["slug"], c["count"]) for c in free_cats])

    ids = set()
    for c in free_cats:
        slug = c["slug"]
        page = 1
        while page <= 120:
            url = f"{BASE}/?product_cat={slug}" + ("" if page == 1 else f"&paged={page}")
            rr = slow(s, url)
            if not rr or rr.status_code != 200:
                print(f"  {slug} p{page} -> {getattr(rr,'status_code','ERR')}"); break
            prod = set(re.findall(r'class="product type-product post-(\d+)', rr.text))
            if not prod:
                break
            before = len(ids)
            ids |= prod
            if page % 10 == 0:
                print(f"  {slug} p{page} 累计 {len(ids)}")
            if len(ids) == before and page > 1:
                break
            page += 1
            time.sleep(1.2)

    print(f"\n★ katempl 免费产品 {len(ids)} 个")
    Path("kat_free_ids.json").write_text(json.dumps(sorted(ids)), encoding="utf-8")


if __name__ == "__main__":
    main()