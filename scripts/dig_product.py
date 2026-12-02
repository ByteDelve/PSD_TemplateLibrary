#!/usr/bin/env python3
"""dig_product.py —— 深挖产品页里的 dropbox 引用与下载按钮逻辑"""
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mytempl.cc"
SLUG = "congo-visa-template-in-psd-format-2026-present"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(f"{BASE}/{SLUG}/", timeout=60)
    h = r.text

    print("### dropbox 上下文")
    for m in re.finditer(r"dropbox", h, re.I):
        seg = re.sub(r"\s+", " ", h[max(0, m.start() - 300):m.start() + 300])
        print("  ...", seg[:600], "\n")

    print("### download 上下文")
    for m in re.finditer(r"download", h, re.I):
        seg = re.sub(r"\s+", " ", h[max(0, m.start() - 200):m.start() + 260])
        print("  ...", seg[:460], "\n")

    print("### downloadable 上下文")
    for m in re.finditer(r"downloadable", h, re.I):
        seg = re.sub(r"\s+", " ", h[max(0, m.start() - 150):m.start() + 200])
        print("  ...", seg[:350], "\n")


if __name__ == "__main__":
    main()