#!/usr/bin/env python3
"""
hunt_ru.py —— 用俄语/土耳其语关键词在 Yandex/Bing 找模板站

要点：只提取「搜索结果块」里的真实链接，不抓页面所有 a 标签（上次就是这么被导航链污染的）。
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

QUERIES_RU = [
    "шаблон паспорта psd скачать",
    "бланк водительского удостоверения psd",
    "шаблон id карты psd бесплатно",
    "макет паспорта psd исходник",
    "psd шаблон документов купить",
    "шаблон свидетельства о рождении psd",
]

QUERIES_TR = [
    "ehliyet psd şablonu indir",
    "pasaport psd şablonu",
    "kimlik kartı psd şablon",
]

QUERIES_EN = [
    "passport psd template download site",
    "driving licence psd template editable download",
]

ENGINES = [
    ("yandex", "https://yandex.com/search/?text={q}&lr=213"),
    ("bing", "https://www.bing.com/search?q={q}&setlang=ru"),
    ("mojeek", "https://www.mojeek.com/search?q={q}"),
]

SKIP = ("yandex.", "bing.", "mojeek.", "google", "w3.org", "schema.org",
        "wikipedia", "youtube", "pinterest", "facebook", "twitter", "instagram",
        "t.me", "reddit", "quora", "amazon.", "ebay.", "etsy.", "adobe.",
        "behance", "dribbble", "vk.com", "ok.ru", "mail.ru", "avito",
        "wildberries", "ozon.", "aliexpress", "yandex", "microsoft",
        "startpage", "duckduckgo", "cloudflare", "gstatic")


def yandex_results(html):
    """Yandex 结果：<a class="Link" href="https://...">"""
    out = re.findall(r'href="(https?://[^"]+)"[^>]*class="[^"]*Link[^"]*"', html)
    out += re.findall(r'<a[^>]+class="[^"]*(?:OrganicTitle-Link|serp-item__link)[^"]*"[^>]+href="(https?://[^"]+)"', html)
    out += re.findall(r'"url":"(https?://[^"]+)"', html)
    return out


def bing_results(html):
    out = re.findall(r'<h2><a href="(https?://[^"]+)"', html)
    out += re.findall(r'<cite>(https?://[^<]+)</cite>', html)
    return out


def generic_results(html):
    out = re.findall(r'<a[^>]+href="(https?://[^"]+)"', html)
    return out


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    domains = Counter()
    allq = ([("yandex", q) for q in QUERIES_RU] +
            [("yandex", q) for q in QUERIES_TR] +
            [("bing", q) for q in QUERIES_EN])

    for eng, q in allq:
        tpl = dict(ENGINES)[eng]
        url = tpl.format(q=quote(q))
        try:
            r = s.get(url, timeout=45)
            if r.status_code != 200:
                print(f"  [{eng}] {r.status_code} :: {q[:36]}")
                time.sleep(3); continue
            h = r.text
            raw = yandex_results(h) if eng == "yandex" else (bing_results(h) if eng == "bing" else generic_results(h))
            found = 0
            for u in raw:
                d = re.sub(r"^https?://", "", u).split("/")[0].lower()
                if any(k in d for k in SKIP):
                    continue
                domains[d] += 1
                found += 1
            print(f"  [{eng}] ok len={len(h)} 提取 {found} 条 :: {q[:36]}")
        except Exception as e:
            print(f"  [{eng}] ERR {type(e).__name__} :: {q[:36]}")
        time.sleep(3)

    print("\n===== 候选域名")
    for d, n in domains.most_common(60):
        print(f"  {n:>3}  {d}")
    Path("candidate_ru.json").write_text(
        json.dumps([d for d, _ in domains.most_common(100)], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()