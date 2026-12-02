#!/usr/bin/env python3
"""bing_debug.py —— 看 Bing 返回的真实结构"""
import re
import sys
from urllib.parse import quote

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    q = "шаблон паспорта psd скачать"
    u = f"https://www.bing.com/search?q={quote(q)}&setmkt=ru-RU"
    r = s.get(u, timeout=50)
    h = r.text
    print("len", len(h))
    print("b_algo 次数:", h.count("b_algo"))
    print("cite 次数:", h.count("<cite"))
    for pat in [r'b_algo.{0,400}', r'<li class="b_algo".{0,300}']:
        m = re.search(pat, h, re.S)
        if m:
            print("\n--- 片段 ---")
            print(re.sub(r"\s+", " ", m.group(0))[:600])
            break
    # 任何 http 链接样例
    links = re.findall(r'https?://[a-z0-9.\-]+\.[a-z]{2,}', h)
    from collections import Counter
    c = Counter(re.sub(r"https?://", "", l).split("/")[0] for l in links)
    print("\n域名 top20:", c.most_common(20))


if __name__ == "__main__":
    main()