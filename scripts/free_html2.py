#!/usr/bin/env python3
"""free_html2.py —— 用 paged=N 正确翻页抓免费分类"""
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
        print(f"\n{'=' * 66}\n{base}")
        ids = set()
        page = 1
        total = None
        while page <= 120:
            url = (f"{base}/?product_cat=free" if page == 1
                   else f"{base}/?product_cat=free&paged={page}")
            r = slow(s, url)
            if not r or r.status_code != 200:
                print(f"  p{page} -> {getattr(r,'status_code','ERR')}"); break
            h = r.text
            if total is None:
                pm = re.search(r'class="woocommerce-pagination".*?</nav>', h, re.S)
                if pm:
                    nums = [int(x) for x in re.findall(r'>(\d+)<', pm.group(0)) if x.isdigit()]
                    total = max(nums) if nums else None
                    print(f"  总页数: {total}")
            prod = set(re.findall(r'class="product type-product post-(\d+)', h))
            if not prod:
                print(f"  p{page}: 无产品，停止"); break
            before = len(ids)
            ids |= prod
            if page % 10 == 0 or page <= 3:
                print(f"  p{page}: +{len(ids)-before}  累计 {len(ids)}")
            if len(ids) == before and page > 2:
                print(f"  p{page}: 无新增，停止"); break
            page += 1
            time.sleep(0.9)

        out[base] = sorted(ids)
        print(f"  ★ 免费产品 {len(ids)} 个")

    Path("free_ids.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\n===== 汇总 =====")
    for k, v in out.items():
        print(f"{k:30s} {len(v):>5}")


if __name__ == "__main__":
    main()