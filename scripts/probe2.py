#!/usr/bin/env python3
"""probe2.py —— 深挖 freestatements.net 分类页 + mr-verify.net"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### freestatements.net 分类页")
    for c in ["category/united-states/index.html", "category/united-kingdom/index.html"]:
        u = f"https://freestatements.net/{c}"
        r = s.get(u, timeout=45)
        print(f"  {c}: {r.status_code} len={len(r.text)}")
        links = sorted(set(re.findall(r'href="([^"]+\.html)"', r.text)))
        print(f"    条目 {len(links)} 个，样例: {links[:3]}")
        if links:
            sub = f"https://freestatements.net/{c.rsplit('/', 1)[0]}/{links[0].lstrip('./')}"
            rr = s.get(sub, timeout=45)
            print(f"    详情页 {sub[-50:]}: {rr.status_code} len={len(rr.text)}")
            dl = sorted(set(re.findall(r'href="([^"]*(?:\.zip|\.pdf|\.psd|download)[^"]*)"', rr.text, re.I)))
            print(f"    下载链接 {len(dl)}: {dl[:5]}")
        time.sleep(2)

    print("\n### mr-verify.net")
    for u in ["https://mr-verify.net/", "https://mr-verify.net/wp-json/wc/store/products?per_page=1"]:
        try:
            r = s.get(u, timeout=45)
            print(f"  {u}: {r.status_code} len={len(r.text)}")
            if "wp-json" in u and r.status_code == 200:
                print("     total:", r.headers.get("x-wp-total"))
            elif r.status_code == 200:
                m = re.search(r"<title>(.*?)</title>", r.text, re.S)
                print("     title:", (re.sub(r"\s+", " ", m.group(1)).strip() if m else "?")[:60])
        except Exception as e:
            print(f"  {u}: ERR {type(e).__name__}")
        time.sleep(2)


if __name__ == "__main__":
    main()