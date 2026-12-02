#!/usr/bin/env python3
"""
prefix_hunt.py —— 按站群命名规律枚举域名

已知站群：mytempl / katempl / gotempl / datempl / intempl / shotempl /
          axtempl / edutempl / faketempl / idtempl + templ / templ.cc / templ.pro
规律：{prefix}templ.{cc|pro|com}
"""
import json
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

PREFIXES = [
    "my", "ka", "go", "da", "in", "sho", "ax", "edu", "fake", "id", "passport",
    "buy", "free", "best", "psd", "doc", "visa", "pp", "crea", "pro", "top",
    "new", "net", "web", "shop", "store", "world", "global", "uni", "prime",
    "first", "one", "big", "smart", "easy", "fast", "quick", "insta", "auto",
    "digital", "smart", "ex", "up", "all", "any", "t", "u", "v",
]
TLDS = ["cc", "pro", "com"]

# 已确认存在，跳过
KNOWN = {"mytempl.cc", "katempl.cc", "gotempl.cc", "datempl.cc", "intempl.cc",
         "shotempl.pro", "axtempl.com", "edutempl.cc", "faketempl.com",
         "idtempl.com", "templ.cc", "templ.pro", "templ.com"}


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    found = {}

    cands = []
    for p in PREFIXES:
        for tld in TLDS:
            d = f"{p}templ.{tld}"
            if d not in KNOWN:
                cands.append(d)
    for tld in TLDS:
        cands.append(f"templ.{tld}")

    print(f"候选 {len(cands)} 个")
    for i, d in enumerate(cands, 1):
        try:
            r = s.get(f"https://{d}/", timeout=25, allow_redirects=True)
            if r.status_code == 200 and len(r.text) > 5000:
                title = ""
                import re
                m = re.search(r"<title>(.*?)</title>", r.text, re.S)
                if m:
                    title = re.sub(r"\s+", " ", m.group(1))[:50]
                found[d] = {"len": len(r.text), "title": title}
                print(f"  ✅ {d:22s} {len(r.text):>7}B  {title}")
        except Exception:
            pass
        if i % 30 == 0:
            print(f"  ... {i}/{len(cands)} 命中 {len(found)}")
        time.sleep(0.8)

    print(f"\n★ 发现 {len(found)} 个存活站点")
    Path("prefix_hits.json").write_text(
        json.dumps(found, ensure_ascii=False, indent=2), encoding="utf-8")
    for d, v in found.items():
        print(f"  {d:24s} {v['title']}")


if __name__ == "__main__":
    main()