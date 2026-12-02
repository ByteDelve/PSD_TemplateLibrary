#!/usr/bin/env python3
"""test_free_handler.py —— 验证 download_free_product 是否只对免费产品生效"""
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def probe(s, base, pid):
    url = f"{base}?download_free_product={pid}"
    try:
        r = s.get(url, timeout=40, allow_redirects=False)
        loc = r.headers.get("location") or ""
        body = r.text[:200].replace("\n", " ")
        return r.status_code, loc, body
    except Exception as e:
        return -1, "", f"{type(e).__name__}"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    base = "https://mytempl.cc"

    # 取一批产品 id：一个已知免费的、几个付费的
    print("### 取产品样本")
    r = s.get(base + "/wp-json/wc/store/products?per_page=8", timeout=45)
    items = r.json()
    for it in items:
        pid = it["id"]
        code, loc, body = probe(s, base, pid)
        tag = "OK" if loc else "-"
        print(f"  {pid:>7} ${it['prices']['price']:>4}  [{code}] {tag}  {it['name'][:40]}")
        if loc:
            print(f"          -> {loc[:110]}")

    # 已知免费项（首页挂的）
    print("\n### 已知免费项对照")
    for pid in ["101552", "101553", "103175"]:
        code, loc, body = probe(s, base, pid)
        print(f"  {pid:>7} [{code}] {'OK' if loc else '-'} {loc[:90]}")


if __name__ == "__main__":
    main()