#!/usr/bin/env python3
"""
gate_test.py —— 对剩余站点逐个测 download 门禁（针对具体产品）
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def test(base, pid):
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for url in [f"{base}/?download_free_product={pid}",
                f"{base}/?download_free_product={pid}&free=1"]:
        try:
            r = s.get(url, timeout=60, allow_redirects=False)
            loc = r.headers.get("location") or ""
            if loc:
                return "OPEN", loc
            if "turnstile" in (r.text or "").lower():
                return "TURNSTILE", ""
            return f"OTHER/{r.status_code}", ""
        except Exception as e:
            return f"ERR/{type(e).__name__}", ""
    return "?", ""


def main():
    cat = json.loads(open("psd_catalog.json", encoding="utf-8").read())
    targets = ["https://www.shotempl.pro", "https://intempl.cc", "https://shotempl.cc",
               "https://extempl.cc"]
    for base in targets:
        host = re.sub(r"^https?://", "", base)
        items = cat.get(host, [])
        zero = [x for x in items if float(x["price"] or 0) == 0
                and re.search(r"passport|licen|driv|visa|national id", x["name"], re.I)]
        print(f"\n=== {host}  $0 证件类 {len(zero)}")
        for x in zero[:6]:
            st, loc = test(base, x["id"])
            print(f"  {x['name'][:52]:54s} -> {st:12s} {loc[:60]}")
            time.sleep(1)


if __name__ == "__main__":
    main()