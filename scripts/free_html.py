#!/usr/bin/env python3
"""free_html.py —— 走 /?product_cat=free 的 HTML 分页，抓真正的免费产品"""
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
    out = {}

    for base in SITES:
        print(f"\n{'=' * 68}\n{base}")
        ids = []
        page = 1
        total_pages = None
        while page <= 80:
            url = f"{base}/?product_cat=free&product-page={page}" if page > 1 \
                else f"{base}/?product_cat=free"
            r = slow(s, url)
            if not r or r.status_code != 200:
                print(f"  page {page} -> {getattr(r,'status_code','ERR')}")
                break
            h = r.text
            if total_pages is None:
                m = re.search(r'page-numbers[^>]*>.*?(\d+)</a>\s*</nav>', h, re.S)
                n = re.findall(r'data-page="(\d+)"|/page/(\d+)', h)
                print(f"  first page len={len(h)}")
                # WooCommerce 分页
                pm = re.search(r'class="woocommerce-pagination".*?</nav>', h, re.S)
                if pm:
                    nums = [int(x) for x in re.findall(r'>(\d+)<', pm.group(0)) if x.isdigit()]
                    if nums:
                        total_pages = max(nums)
                        print(f"  总页数(HTML 分页): {total_pages}")

            # 抓产品链接 + download_free_product
            found = re.findall(r"download_free_product=(\d+)", h)
            prod = re.findall(r'class="product type-product post-(\d+)', h)
            ids += found + prod
            uniq = sorted(set(ids))
            print(f"  page {page}: 本条 {len(found)}+{len(prod)}，累计唯一 {len(uniq)}")

            if total_pages and page >= total_pages:
                break
            # 没产品了就停
            if not found and not prod:
                break
            page += 1
            time.sleep(1.2)

        # 顺带从 REST 拿名字
        names = {}
        for i in range(0, min(len(ids), 400), 100):
            chunk = sorted(set(ids))[i:i + 100]
            rr = slow(s, f"{base}/wp-json/wc/store/products?include={','.join(map(str,chunk))}&per_page=100")
            if rr and rr.status_code == 200:
                for x in rr.json():
                    names[x["id"]] = {"name": x["name"], "price": x["prices"]["price"],
                                      "slug": x["slug"]}
        out[base] = {"ids": sorted(set(ids)), "meta": names}
        print(f"  ★ 唯一产品 id {len(set(ids))} 个，拿到详情 {len(names)} 个")

    Path("free_html.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n===== 汇总 =====")
    for k, v in out.items():
        print(f"{k:30s} {len(v['ids'])} 个 id")


if __name__ == "__main__":
    main()