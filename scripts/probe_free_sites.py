#!/usr/bin/env python3
"""probe_free_sites.py —— 查明确标榜免费的站点"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://freestatements.net", "https://driverlicensetemplate.com"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in SITES:
        print(f"\n{'=' * 64}\n{base}")
        r = s.get(base + "/", timeout=45)
        print(f"  {r.status_code} len={len(r.text)}")
        h = r.text
        m = re.search(r"<title>(.*?)</title>", h, re.S)
        print("  title:", (re.sub(r"\s+", " ", m.group(1)).strip() if m else "?")[:70])

        # 下载相关链接
        dl = sorted(set(re.findall(r'href="([^"]*(?:download|\.zip|\.psd|\.pdf|free)[^"]*)"', h, re.I)))
        print(f"  下载相关 href {len(dl)} 个:")
        for d in dl[:12]:
            print("     ", d[:100])

        # 分类页
        cats = sorted(set(re.findall(r'href="([^"]*categor[^"]*)"', h, re.I)))
        print(f"  分类页 {len(cats)} 个:")
        for c in cats[:10]:
            print("     ", c[:100])

        # 是否有 sitemap
        for sm in ["/sitemap.xml", "/sitemap_index.xml"]:
            try:
                rr = s.get(base + sm, timeout=30)
                if rr.status_code == 200 and ("<urlset" in rr.text or "<sitemapindex" in rr.text):
                    n = len(re.findall(r"<loc>", rr.text))
                    print(f"  {sm}: {n} 条")
            except Exception:
                pass
        time.sleep(2)


if __name__ == "__main__":
    main()