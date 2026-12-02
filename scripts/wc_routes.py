#!/usr/bin/env python3
"""wc_routes.py —— 列出 Store API 路由，找下载/订单相关端点"""
import json
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(f"{BASE}/wp-json/wc/store", timeout=45)
    print("status", r.status_code)
    try:
        j = r.json()
        for route in j.get("routes", {}):
            print("  ", route)
    except Exception:
        print(r.text[:300])

    print("\n### 全局 REST 路由里下载相关")
    r = s.get(f"{BASE}/wp-json/", timeout=60)
    if r.status_code == 200:
        j = r.json()
        for k in j.get("routes", {}):
            if re.search(r"download|order|license|account", k, re.I):
                print("  ", k)


if __name__ == "__main__":
    main()