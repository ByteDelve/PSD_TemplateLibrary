#!/usr/bin/env python3
"""
site_survey.py —— 逐站侦察：平台、总产品数、免费项数、sitemap 覆盖

对每个站点：
  1. 识别平台（WooCommerce / OpenCart / RiPro）
  2. 抓 sitemap（多种路径）统计产品总数
  3. 抓首页/分类页统计 download_free_product
  4. 判断下载通道（dropbox / 直链 / 付费）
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

SITES = [
    "https://mytempl.cc",
    "https://katempl.cc",
    "https://www.shotempl.pro",
    "https://axtempl.com",
    "https://edutempl.cc",
    "https://faketempl.com",
    "https://www.passportclouds.com",
    "https://idtempl.com",
    "https://www.psdstencil.cc",
]

SITEMAP_PATHS = [
    "/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml",
    "/sitemap-index.xml", "/product-sitemap.xml", "/page-sitemap.xml",
    "/sitemap1.xml", "/sitemap_products_1.xml",
]


def get(s, url, timeout=45):
    try:
        return s.get(url, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return None


def detect_platform(html):
    sigs = {
        "WooCommerce": ["woocommerce", "wc-block"],
        "OpenCart": ["opencart", "route=product"],
        "RiPro": ["ripro-v5", "zb_get_pay"],
        "WordPress": ["wp-content"],
        "AList": ["AList"],
    }
    hits = [k for k, vs in sigs.items() if any(v.lower() in html.lower() for v in vs)]
    return ",".join(hits) or "?"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    report = {}

    for base in SITES:
        print(f"\n{'=' * 72}\n{base}")
        rec = {"sitemaps": {}, "free_ids": [], "product_links": 0, "shop_links": []}

        r = get(s, base + "/")
        if not r:
            print("  无法访问"); rec["status"] = "unreachable"
            report[base] = rec; continue
        rec["status"] = r.status_code
        rec["platform"] = detect_platform(r.text)
        print(f"  status={r.status_code} len={len(r.text)} platform={rec['platform']}")

        # sitemap
        for p in SITEMAP_PATHS:
            rr = get(s, base + p, timeout=30)
            if rr and rr.status_code == 200 and ("<urlset" in rr.text or "<sitemapindex" in rr.text):
                urls = re.findall(r"<loc>(.*?)</loc>", rr.text)
                rec["sitemaps"][p] = {"count": len(urls), "sample": urls[:3]}
                kinds = Counter()
                for u in urls:
                    if "/product" in u: kinds["product"] += 1
                    elif "/category" in u: kinds["category"] += 1
                    elif "/item" in u: kinds["item"] += 1
                print(f"  sitemap {p}: {len(urls)} loc  {dict(kinds)}")
                if urls and urls[0].endswith(".xml") or "<sitemapindex" in rr.text:
                    # 索引型，抓前 6 个子地图
                    for sub in urls[:6]:
                        r2 = get(s, sub, timeout=30)
                        if r2 and r2.status_code == 200:
                            n = len(re.findall(r"<loc>", r2.text))
                            rec["sitemaps"].setdefault(p + " -> " + sub, {"count": n})
                            print(f"     sub {sub.split('/')[-1]}: {n} loc")
                            time.sleep(0.2)
                break

        # 首页 + 全站链接里的免费项
        ids = set(re.findall(r"download_free_product=(\d+)", r.text))
        rec["free_ids"] = sorted(ids)
        print(f"  首页免费项: {len(ids)}")

        # 抓首页所有站内链接，看 shop/category 结构
        links = set(re.findall(r'href="([^"]+)"', r.text))
        shop = [l for l in links if re.search(r"(categor|shop|product|items/)", l)]
        rec["shop_links"] = sorted(shop)[:12]
        print(f"  shop/category 链接: {len(shop)} 例: {rec['shop_links'][:4]}")

        report[base] = rec
        time.sleep(1)

    Path("site_survey.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n\n===== 汇总 =====")
    for k, v in report.items():
        print(f"{k:38s} {v.get('status')}  free={len(v.get('free_ids', [])):<5} "
              f"maps={len(v.get('sitemaps', {}))}  {v.get('platform', '?')}")


if __name__ == "__main__":
    main()