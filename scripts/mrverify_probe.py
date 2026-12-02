#!/usr/bin/env python3
"""mrverify_probe.py —— 探测 mr-verify.net 的免费池与门禁"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### 分类")
    r = s.get(f"{BASE}/wp-json/wc/store/products/categories?per_page=100", timeout=45)
    if r.status_code == 200:
        cats = r.json()
        print(f"  {len(cats)} 个分类")
        for c in cats:
            if "free" in c["slug"].lower() or c["count"] > 500:
                print(f"    id={c['id']:>4} {c['slug']:<30} count={c['count']}")

    print("\n### $0 产品")
    r = s.get(f"{BASE}/wp-json/wc/store/products?per_page=20&orderby=price&order=asc", timeout=45)
    if r.status_code == 200:
        items = r.json()
        print("  最低价:", [x["prices"]["price"] for x in items[:10]])
        zero = [x for x in items if x["prices"]["price"] in ("0", "0.00")]
        print(f"  $0 数量: {len(zero)}")
        for x in zero[:5]:
            print(f"    {x['id']} {x['name'][:50]}")

    print("\n### 免费下载参数")
    for path in ["/?product_cat=free", "/?s=free+passport", "/free-templates/"]:
        rr = s.get(BASE + path, timeout=45)
        if rr.status_code != 200:
            print(f"  {path}: {rr.status_code}"); continue
        ids = sorted(set(re.findall(r"download_free_product=(\d+)", rr.text)))
        print(f"  {path}: {len(ids)} 个 download id")
        if ids:
            rr2 = s.get(f"{BASE}/?download_free_product={ids[0]}", timeout=45, allow_redirects=False)
            print(f"     测试 {ids[0]} -> {rr2.status_code} {(rr2.headers.get('location') or '')[:70]}")
            if rr2.status_code == 200 and "turnstile" in rr2.text.lower():
                print("     TURNSTILE")
        time.sleep(1)

    print("\n### 首页链接结构")
    r = s.get(BASE + "/", timeout=45)
    links = sorted(set(re.findall(r'href="([^"]*(?:download|free|psd)[^"]*)"', r.text, re.I)))
    print(f"  {len(links)} 个，样例:")
    for l in links[:10]:
        print("    ", l[:100])


if __name__ == "__main__":
    main()