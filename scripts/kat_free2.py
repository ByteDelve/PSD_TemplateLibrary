#!/usr/bin/env python3
"""kat_free2.py —— 用 download_free_product 正则翻页抓 katempl/其他站免费项"""
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://katempl.cc"
SLUG = sys.argv[2] if len(sys.argv) > 2 else "free"
MAXP = int(sys.argv[3]) if len(sys.argv) > 3 else 160


def slow(s, url, tries=5):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code in (429, 520, 522):
                time.sleep(10 + i * 10); continue
            return r
        except Exception:
            time.sleep(5)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    ids = set()
    page = 1
    total = None
    while page <= MAXP:
        url = f"{BASE}/?product_cat={SLUG}" + ("" if page == 1 else f"&paged={page}")
        r = slow(s, url)
        if not r or r.status_code != 200:
            print(f"p{page} -> {getattr(r,'status_code','ERR')}"); break
        h = r.text
        if total is None:
            pm = re.search(r'woocommerce-pagination.*?</nav>', h, re.S)
            if pm:
                nums = [int(x) for x in re.findall(r'>(\d+)<', pm.group(0)) if x.isdigit()]
                total = max(nums) if nums else None
                print(f"总页数 {total}")
        found = set(re.findall(r"download_free_product=(\d+)", h))
        if not found:
            print(f"p{page} 无 download 链接，停止"); break
        before = len(ids)
        ids |= found
        if page % 10 == 0 or page <= 2:
            print(f"p{page} +{len(ids)-before} 累计 {len(ids)}")
        if len(ids) == before and page > 2:
            print(f"p{page} 无新增，停止"); break
        page += 1
        time.sleep(1.2)

    print(f"\n★ {BASE} [{SLUG}] 免费项 {len(ids)}")
    out = Path(f"free_{BASE.split('//')[1].split('.')[0]}_{SLUG}.json")
    out.write_text(json.dumps(sorted(ids)), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()