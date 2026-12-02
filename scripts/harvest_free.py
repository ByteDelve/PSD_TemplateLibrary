#!/usr/bin/env python3
"""
harvest_free.py —— 扫同站群所有页面，穷举 download_free_product

站群：mytempl.cc / katempl.cc / shotempl.pro / axtempl.com / edutempl.cc
首页只挂 15~20 个，但分类页、分页、sitemap 里可能藏着更多。
"""

import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = [
    "https://mytempl.cc",
    "https://katempl.cc",
    "https://www.shotempl.pro",
    "https://axtempl.com",
    "https://edutempl.cc",
]

START_PAGES = ["/", "/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml",
               "/product-sitemap.xml", "/category-sitemap.xml",
               "/?s=passport", "/?s=driving", "/?s=id+card", "/?s=psd"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    seen_ids = {}
    visited = set()
    queue = []

    for base in SITES:
        for p in START_PAGES:
            queue.append(base + p)

    pages = 0
    while queue and pages < 400:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        try:
            r = s.get(url, timeout=45, allow_redirects=True)
        except Exception as e:
            continue
        pages += 1
        html = r.text
        host = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]

        ids = re.findall(r"download_free_product=(\d+)", html)
        for i in ids:
            seen_ids.setdefault(f"{host}:{i}", url)

        # 站内链接入队（同域）
        for href in re.findall(r'href="([^"]+)"', html):
            if href.startswith(("javascript:", "#", "mailto:", "tel:")):
                continue
            full = urljoin(url + "/", href)
            if host not in full:
                continue
            if full in visited:
                continue
            if re.search(r"(category|product|shop|page/\d|tag/|sitemap)", full):
                queue.append(full)

        if pages % 20 == 0:
            print(f"  已扫 {pages} 页，累计免费项 {len(seen_ids)}")

    print(f"\n扫了 {pages} 页，发现 {len(seen_ids)} 个免费项")
    Path("free_all.json").write_text(
        json.dumps(seen_ids, ensure_ascii=False, indent=2), encoding="utf-8")

    for k, v in list(seen_ids.items())[:30]:
        print(f"  {k:28s} <- {v[:60]}")


if __name__ == "__main__":
    main()