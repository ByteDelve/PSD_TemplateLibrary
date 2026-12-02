#!/usr/bin/env python3
"""free_size.py —— 量每个站 free 分类的真实页数/产品数"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://intempl.cc", "https://gotempl.cc", "https://www.templ.pro",
         "https://www.templ.cc", "https://mytempl.com"]


def slow(s, url, tries=4):
    for i in range(tries):
        try:
            r = s.get(url, timeout=50)
            if r.status_code in (429, 520, 522):
                time.sleep(10); continue
            return r
        except Exception:
            time.sleep(4)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}
    for base in SITES:
        print(f"\n=== {base}")
        # 分类清单里找 free
        r = slow(s, f"{base}/wp-json/wc/store/products/categories?per_page=100")
        cat = None
        if r and r.status_code == 200:
            for c in r.json():
                if c["slug"] == "free":
                    cat = c
                    print(f"  free 分类 id={c['id']} count={c['count']}")
                    break

        # 首页 free 分页总数
        r = slow(s, f"{base}/?product_cat=free")
        pages = None
        if r and r.status_code == 200:
            pm = re.search(r'woocommerce-pagination.*?</nav>', r.text, re.S)
            if pm:
                nums = [int(x) for x in re.findall(r'>(\d+)<', pm.group(0)) if x.isdigit()]
                pages = max(nums) if nums else None
            n = len(set(re.findall(r"download_free_product=(\d+)", r.text)))
            print(f"  首页 free: {n} 个/页，总页数 {pages}  => 约 {(pages or 0) * n} 个")
        out[base] = {"cat_count": cat["count"] if cat else None,
                     "pages": pages, "per_page": n if r else 0}
        time.sleep(2)

    print("\n===== 汇总")
    for k, v in out.items():
        print(f"{k:30s} cat={v['cat_count']} pages={v['pages']} per_page={v['per_page']}")


if __name__ == "__main__":
    main()