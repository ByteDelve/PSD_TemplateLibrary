#!/usr/bin/env python3
"""
tg_hunt.py —— 读 Telegram 频道公开预览页 + 站点联系页，找更多供货渠道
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

TG_CHANNELS = ["psdstencil", "psdstencilbot", "templcc", "katempl", "mytempl",
               "gotempl", "shotempl", "psd_stencil"]

SITE_PAGES = [
    "https://www.psdstencil.cc/contacts.html",
    "https://katempl.cc/contacts/",
    "https://mytempl.cc/contacts/",
    "https://gotempl.cc/contacts/",
    "https://www.passportclouds.com/contacts.html",
    "https://www.passportclouds.com/contacts/index.html",
    "https://faketempl.com/index.php?route=information/contact",
]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### Telegram 频道公开预览")
    for ch in TG_CHANNELS:
        url = f"https://t.me/s/{ch}"
        try:
            r = s.get(url, timeout=40)
            ok = r.status_code == 200 and "tgme_channel_info" in r.text or "tgme_widget_message" in r.text
            print(f"  t.me/s/{ch}: {r.status_code} len={len(r.text)} {'✅有内容' if ok else ''}")
            if ok:
                # 抓频道里出现的域名/文件
                for d in set(re.findall(r"https?://([a-z0-9.\-]+\.[a-z]{2,})", r.text)):
                    print(f"      link -> {d}")
        except Exception as e:
            print(f"  t.me/s/{ch}: ERR {type(e).__name__}")
        time.sleep(2)

    print("\n### 站点联系页外链")
    extra = Counter()
    for u in SITE_PAGES:
        try:
            r = s.get(u, timeout=45)
            if r.status_code != 200:
                print(f"  {u}: {r.status_code}"); continue
            links = set(re.findall(r"https?://([a-z0-9.\-]+\.[a-z]{2,})", r.text))
            links = {l for l in links if not any(k in l for k in
                     ("google", "gstatic", "w.org", "schema", "cloudflare",
                      "jsdelivr", "jquery", "bootstrap"))}
            print(f"  {u}: {len(links)} 个域名 {sorted(links)[:8]}")
            for l in links:
                extra[l] += 1
        except Exception as e:
            print(f"  {u}: ERR {type(e).__name__}")
        time.sleep(2)

    print("\n===== 联系页域名")
    for d, n in extra.most_common(40):
        print(f"  {n:>2}  {d}")


if __name__ == "__main__":
    main()