#!/usr/bin/env python3
"""
mojeek_hunt.py —— 用 Mojeek 搜索（结构简单，好解析）
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

QUERIES = [
    "passport psd template editable download",
    "driving licence psd template editable",
    "id card psd template editable download",
    "шаблон паспорта psd",
    "бланк документов psd",
    "fake id psd template",
    "document psd template store",
    "passport mockup psd layered",
]

SKIP = ("mojeek", "google", "w3.org", "schema.org", "wikipedia", "youtube",
        "pinterest", "facebook", "twitter", "instagram", "t.me", "reddit",
        "quora", "amazon.", "ebay.", "etsy.", "adobe.", "behance", "dribbble",
        "vk.com", "ok.ru", "avito", "aliexpress", "microsoft", "cloudflare")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    domains = Counter()

    for q in QUERIES:
        url = f"https://www.mojeek.com/search?q={quote(q)}"
        try:
            r = s.get(url, timeout=45)
            if r.status_code != 200:
                print(f"  {r.status_code} :: {q[:40]}"); time.sleep(4); continue
            h = r.text
            # Mojeek 结果：<a class="ob" href="..."> 或 <h2><a href="...">
            res = re.findall(r'<a[^>]+class="[^"]*ob[^"]*"[^>]+href="(https?://[^"]+)"', h)
            res += re.findall(r'<h2>\s*<a[^>]+href="(https?://[^"]+)"', h)
            res += re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*class="[^"]*title', h)
            seen = set()
            for u in res:
                d = re.sub(r"^https?://", "", u).split("/")[0].lower()
                if d in seen or any(k in d for k in SKIP):
                    continue
                seen.add(d)
                domains[d] += 1
            print(f"  ok {len(h)}B 结果 {len(seen)} 个域 :: {q[:40]}")
        except Exception as e:
            print(f"  ERR {type(e).__name__} :: {q[:40]}")
        time.sleep(4)

    print("\n===== 候选")
    for d, n in domains.most_common(50):
        print(f"  {n:>2}  {d}")
    Path("mojeek_domains.json").write_text(
        json.dumps([d for d, _ in domains.most_common(100)], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()