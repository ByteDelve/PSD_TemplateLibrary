#!/usr/bin/env python3
"""probe_ripro.py —— 找 RiPro v5 主题的下载 AJAX 端点"""
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

ITEM = sys.argv[1] if len(sys.argv) > 1 else "https://www.psdstencil.cc/1033.html"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(ITEM, timeout=40)
    h = r.text

    js = sorted(set(re.findall(r'src="([^"]*ripro[^"]*\.js[^"]*)"', h)))
    print("theme js:", js[:8])

    acts = sorted(set(re.findall(r'action["\':= ]+([a-z_]{4,40})', h)))
    print("actions:", acts[:30])

    for pat in ["ajax_url", "ajaxurl", "admin-ajax", "pay_post", "downurl", "download_modal"]:
        for m in re.finditer(pat, h, re.I):
            seg = re.sub(r"\s+", " ", h[max(0, m.start() - 100):m.start() + 180])
            print(f"[{pat}] {seg[:240]}")
            break

    # inline script 里的 data-id / data-type
    for m in re.finditer(r'js-pay-action[^>]*', h):
        print("[pay]", m.group(0)[:260])


if __name__ == "__main__":
    main()