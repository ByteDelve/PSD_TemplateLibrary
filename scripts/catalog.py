#!/usr/bin/env python3
"""
catalog.py —— 建立全网 PSD 商品目录（名称 / 价格 / 站点 / 链接）

对每个 WooCommerce 站，用 Store API 的 search 参数服务端过滤，
拉出所有名称含 "PSD" 或 "Photoshop" 的产品，记录价格。
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

STORES = [
    "https://mytempl.cc", "https://katempl.cc", "https://gotempl.cc",
    "https://datempl.cc", "https://intempl.cc", "https://shotempl.cc",
    "https://extempl.cc", "https://www.shotempl.pro",
    "https://roposh.com", "https://mr-verify.net",
    "https://quickedit.is", "https://psdhd.com", "https://idprolab.com",
    "https://documentsstudio.com", "https://idket.net",
]

SEARCHES = ["psd", "photoshop"]


def fetch(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=70)
            if r.status_code in (429, 503, 520, 522):
                time.sleep(10); continue
            return r
        except Exception:
            time.sleep(5)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    catalog = {}

    for base in STORES:
        host = re.sub(r"^https?://", "", base)
        print(f"\n=== {host}")
        seen = {}
        for kw in SEARCHES:
            page = 1
            while page <= 60:
                r = fetch(s, f"{base}/wp-json/wc/store/products?search={kw}"
                             f"&per_page=100&page={page}")
                if not r or r.status_code != 200:
                    break
                try:
                    items = r.json()
                except Exception:
                    break
                if not items:
                    break
                for x in items:
                    nm = x["name"]
                    if not re.search(r"\bPSD\b|Photoshop", nm, re.I):
                        continue
                    seen[x["id"]] = {
                        "id": x["id"], "name": nm, "slug": x["slug"],
                        "price": x["prices"]["price"],
                        "currency": x["prices"].get("currency_code", ""),
                        "type": x["type"],
                        "variations": [v["id"] for v in (x.get("variations") or [])],
                        "permalink": x.get("permalink", ""),
                    }
                if len(items) < 100:
                    break
                page += 1
                time.sleep(0.8)
            print(f"  search={kw}: 累计 {len(seen)}")
            time.sleep(1.5)

        catalog[host] = list(seen.values())
        prices = [float(v["price"]) for v in seen.values() if v["price"]]
        if prices:
            print(f"  ★ {len(seen)} 个 PSD 产品，价格 {min(prices)}~{max(prices)}，"
                  f"均价 {sum(prices)/len(prices):.1f}")
        json.dump(catalog, open("psd_catalog.json", "w"), ensure_ascii=False, indent=1)

    print("\n\n===== 全网 PSD 产品汇总")
    total = 0
    for k, v in catalog.items():
        prices = [float(x["price"]) for x in v if x["price"]]
        free = sum(1 for x in v if x["price"] in ("0", "0.00"))
        if v:
            print(f"  {k:26s} {len(v):>5} 个  $0={free:>3}  "
                  f"价 {min(prices) if prices else 0}~{max(prices) if prices else 0}")
        total += len(v)
    print(f"\n合计 {total} 个 PSD 商品")


if __name__ == "__main__":
    main()