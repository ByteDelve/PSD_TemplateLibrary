#!/usr/bin/env python3
"""
hunt_sites.py —— 用代理做多引擎搜索，收集 KYC PSD 模板站点

查询词覆盖英/俄/中文，避免只吃单一语区结果。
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
    "passport psd template free download editable",
    "driver license psd template free download editable",
    "id card psd template free download fully editable",
    "паспорт psd шаблон скачать бесплатно",
    "водительское удостоверение psd шаблон",
    "fake id card psd template free",
    "visa psd template editable free",
    "national id psd mockup free",
]

ENGINES = [
    ("duckduckgo", "https://html.duckduckgo.com/html/?q={q}"),
    ("bing", "https://www.bing.com/search?q={q}&setlang=en&cc=us"),
    ("startpage", "https://www.startpage.com/sp/search?query={q}"),
    ("mojeek", "https://www.mojeek.com/search?q={q}"),
    ("yandex", "https://yandex.com/search/?text={q}"),
]

SKIP = ("duckduckgo", "bing", "microsoft", "startpage", "mojeek", "yandex",
        "google", "w3.org", "schema.org", "wikipedia", "youtube", "pinterest",
        "facebook", "twitter", "instagram", "t.me", "reddit", "quora",
        "amazon.", "ebay.", "etsy.", "adobe.", "behance", "dribbble")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    domains = Counter()
    per_engine = {}

    for name, tpl in ENGINES:
        ok = 0
        for q in QUERIES[:4]:
            url = tpl.format(q=quote(q))
            try:
                r = s.get(url, timeout=45)
                if r.status_code != 200:
                    print(f"  {name}: {r.status_code}")
                    continue
                ok += 1
                for d in re.findall(r"https?://([a-z0-9.\-]+\.[a-z]{2,})", r.text, re.I):
                    d = d.lower()
                    if any(k in d for k in SKIP):
                        continue
                    domains[d] += 1
            except Exception as e:
                print(f"  {name} ERR {type(e).__name__}")
            time.sleep(2)
        per_engine[name] = ok
        print(f"  {name}: {ok}/{len(QUERIES[:4])} 请求成功，累计域名 {len(domains)}")

    print("\n===== 候选域名（按命中次数）")
    top = [d for d, n in domains.most_common(80)]
    for d in top[:60]:
        print(f"  {domains[d]:>3}  {d}")

    Path("candidate_domains.json").write_text(json.dumps(top, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()