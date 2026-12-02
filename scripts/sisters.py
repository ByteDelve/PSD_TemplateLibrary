#!/usr/bin/env python3
"""sisters.py —— 从站群页面挖关联域名（footer/link 交换/广告位）"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

PAGES = [
    "https://katempl.cc/",
    "https://mytempl.cc/",
    "https://www.shotempl.pro/",
    "https://faketempl.com/",
    "https://edutempl.cc/",
    "https://www.passportclouds.com/",
    "https://www.psdstencil.cc/",
]

SKIP = ("google", "gstatic", "fonts.googleapis", "fonts.gstatic", "jsdelivr",
        "cloudflare", "gravatar", "w.org", "schema.org", "w3.org", "youtube",
        "facebook", "twitter", "instagram", "telegram", "t.me", "paypal",
        "stripe", "jquery", "bootstrap", "fontawesome", "cdnjs", "unpkg",
        "gtag", "googletagmanager", "doubleclick", "bing.com", "apple.com",
        "microsoft.com", "amazonaws", "cloudfront")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    hosts = Counter()
    for u in PAGES:
        try:
            r = s.get(u, timeout=50)
            for d in re.findall(r"https?://([a-z0-9.\-]+\.[a-z]{2,})", r.text, re.I):
                d = d.lower()
                if any(k in d for k in SKIP):
                    continue
                hosts[d] += 1
            print(f"  {u} -> {r.status_code}")
        except Exception as e:
            print(f"  {u} ERR {type(e).__name__}")
        import time; time.sleep(2)

    print("\n===== 外部域名")
    for d, n in hosts.most_common(80):
        print(f"  {n:>3}  {d}")
    Path("sister_domains.json").write_text(
        json.dumps([d for d, _ in hosts.most_common(120)], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()