#!/usr/bin/env python3
"""bing_ru.py —— Bing 俄语/土耳其语市场搜索，正确解析结果块"""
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
    ("ru-RU", "шаблон паспорта psd скачать"),
    ("ru-RU", "макет водительского удостоверения psd"),
    ("ru-RU", "psd шаблон документов магазин"),
    ("ru-RU", "бланк id карты psd"),
    ("tr-TR", "pasaport psd şablon indir"),
    ("tr-TR", "ehliyet psd şablonu"),
    ("en-US", "passport psd template store download"),
    ("en-US", "fake document psd template shop"),
]

SKIP = ("bing.", "microsoft", "google", "w3.org", "schema", "wikipedia",
        "youtube", "pinterest", "facebook", "twitter", "instagram", "t.me",
        "reddit", "quora", "amazon.", "ebay.", "etsy.", "adobe.", "behance",
        "dribbble", "vk.com", "ok.ru", "avito", "aliexpress", "gov.", ".gov",
        "canada.ca", "ontario.ca", "state.gov", "usa.gov")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    dom = Counter()
    for mkt, q in QUERIES:
        u = f"https://www.bing.com/search?q={quote(q)}&setmkt={mkt}&count=30"
        try:
            r = s.get(u, timeout=50)
            if r.status_code != 200:
                print(f"  {r.status_code} :: {q[:30]}"); time.sleep(5); continue
            hits = re.findall(r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"', r.text)
            hits += re.findall(r'<a[^>]+class="[^"]*tilk[^"]*"[^>]+href="(https?://[^"]+)"', r.text)
            seen = set()
            for h in hits:
                d = re.sub(r"^https?://", "", h).split("/")[0].lower()
                if d in seen or any(k in d for k in SKIP):
                    continue
                seen.add(d); dom[d] += 1
            print(f"  [{mkt}] {len(r.text):>7}B -> {len(seen)} 域 :: {q[:30]}")
            for d in list(seen)[:6]:
                print(f"       {d}")
        except Exception as e:
            print(f"  ERR {type(e).__name__} :: {q[:30]}")
        time.sleep(5)

    print("\n===== 候选域名")
    for d, n in dom.most_common(40):
        print(f"  {n:>2}  {d}")
    Path("bing_ru.json").write_text(json.dumps([d for d, _ in dom.most_common(80)], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()