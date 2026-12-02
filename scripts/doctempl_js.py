#!/usr/bin/env python3
"""doctempl_js.py —— 分析 checkout 页 JS，找 antibot cookie/token 逻辑"""
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://doctempl.cc"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(f"{BASE}/checkout/", timeout=50)
    h = r.text
    print("len", len(h))

    print("\n### 内联脚本里的 cookie / 存储写入")
    for m in re.finditer(r"document\.cookie\s*=|localStorage\.setItem|sessionStorage\.setItem", h):
        seg = re.sub(r"\s+", " ", h[max(0, m.start() - 120):m.start() + 260])
        print("  ...", seg[:380], "\n")

    print("### 'antibot' / 'challenge' / 'verify' 关键词")
    for kw in ["antibot", "challenge", "verifyRequest", "botCheck", "human"]:
        for m in re.finditer(kw, h, re.I):
            seg = re.sub(r"\s+", " ", h[max(0, m.start() - 150):m.start() + 250])
            print(f"  [{kw}] {seg[:380]}")
            break

    print("\n### 外部脚本")
    for src in sorted(set(re.findall(r'<script[^>]+src="([^"]+)"', h))):
        if any(k in src for k in ("doctempl", "antibot", "bot", "challenge")):
            print("  ★", src)
        elif "wp-content" in src:
            print("   ", src[:110])

    print("\n### 自定义 REST 命名空间")
    r2 = s.get(f"{BASE}/wp-json/", timeout=45)
    if r2.status_code == 200:
        for ns in r2.json().get("namespaces", []):
            if any(k in ns.lower() for k in ("doctempl", "bot", "anti", "custom")):
                print("  ★", ns)
        routes = [k for k in r2.json().get("routes", {}) if "doctempl" in k.lower() or "antibot" in k.lower()]
        for rt in routes[:20]:
            print("   route:", rt)


if __name__ == "__main__":
    main()