#!/usr/bin/env python3
"""scan_psdstencil.py —— 遍历 psdstencil.cc 全站文章，提取网盘分享链接"""
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
API = "https://www.psdstencil.cc/wp-json/wp/v2/posts"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = []
    page = 1
    while page <= 40:
        try:
            r = s.get(API, params={"per_page": 100, "page": page,
                                   "_fields": "id,title,link,content,date"},
                      timeout=60)
        except Exception as e:
            print(f"page {page} ERR {type(e).__name__}")
            time.sleep(3)
            continue
        if r.status_code != 200:
            print(f"page {page} -> {r.status_code}, stop")
            break
        items = r.json()
        if not items:
            break
        for it in items:
            title = re.sub(r"<[^>]+>", "", it["title"]["rendered"]).strip()
            body = it["content"]["rendered"]
            links = sorted(set(re.findall(
                r'https?://[^\s"\'<>]*(?:pan\.psdstencil\.cc|pan\.baidu|lanzou|ctfile|aliyundrive|123pan|quark)[^\s"\'<>]*',
                body, re.I)))
            out.append({"id": it["id"], "title": title, "link": it["link"],
                        "date": it["date"], "pan": links})
        print(f"page {page}: {len(items)} 篇，累计 {len(out)}")
        page += 1
        time.sleep(1)

    Path("psdstencil_index.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    with_pan = [x for x in out if x["pan"]]
    print(f"\n总计 {len(out)} 篇，有网盘链接 {len(with_pan)} 篇")
    for x in with_pan[:15]:
        print(f"  {x['id']:>6} {x['title'][:40]:42s} {x['pan'][0][:70]}")


if __name__ == "__main__":
    main()