#!/usr/bin/env python3
"""
doctempl_ab.py —— 逆向 doctempl.cc 的 doctempl_antibot 机制

排查方向：
  1. 是否 IP 级封禁（换出口是否恢复）
  2. 是否要求额外 header（X- 开头 / woocommerce- 前缀）
  3. 是否要求 cookie（antibot token）
  4. 是否检查 Referer / Origin / UA
  5. 页面 JS 里是否有 token 生成逻辑
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://doctempl.cc"
PID = 25316


def sess():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def try_checkout(s, hdr, label, extra_cookies=None):
    try:
        r = s.post(f"{BASE}/wp-json/wc/store/checkout", json={
            "billing_address": {"first_name": "T", "last_name": "U",
                                "address_1": "1 St", "city": "C", "state": "",
                                "postcode": "00000", "country": "US",
                                "email": "t@example.com", "phone": "000"},
            "shipping_address": {"first_name": "T", "last_name": "U",
                                 "address_1": "1 St", "city": "C", "state": "",
                                 "postcode": "00000", "country": "US"}},
            headers=hdr, timeout=60)
        body = r.text[:150].replace("\n", " ")
        print(f"  {label:34s} -> {r.status_code} {body}")
        return r.status_code
    except Exception as e:
        print(f"  {label:34s} -> ERR {type(e).__name__}")
        return -1


def main():
    s = sess()

    print("### 0. 基础：cart + 加购")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    print("  cart", r.status_code)
    print("  cookies:", [c.name for c in s.cookies.jar] if hasattr(s.cookies, "jar") else "?")

    nonce = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    hdr = {"Content-Type": "application/json", "Nonce": nonce,
           "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}

    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": PID, "quantity": 1}, headers=hdr, timeout=45)
    print("  add-item", r.status_code, r.text[:80])
    if r.status_code in (200, 201):
        nonce = r.headers.get("Nonce") or nonce
        tok = r.headers.get("Cart-Token") or tok
        hdr = {"Content-Type": "application/json", "Nonce": nonce,
               "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}

    print("\n### 1. 基线（当前 header）")
    try_checkout(s, hdr, "baseline")

    print("\n### 2. 逐项变更 header")
    variants = [
        ("无 Origin", {k: v for k, v in hdr.items() if k != "Origin"}),
        ("无 Referer", {k: v for k, v in hdr.items() if k != "Referer"}),
        ("加 X-Requested-With", dict(hdr, **{"X-Requested-With": "XMLHttpRequest"})),
        ("加 X-WP-Nonce", dict(hdr, **{"X-WP-Nonce": nonce})),
        ("UA 换 Firefox", dict(hdr, **{"User-Agent": "Mozilla/5.0 (Windows NT 10.0; rv:130.0) Gecko/20100101 Firefox/130.0"})),
        ("UA 换 Googlebot", dict(hdr, **{"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"})),
    ]
    for label, h in variants:
        try_checkout(s, h, label)
        time.sleep(1)

    print("\n### 3. 看 checkout 页 JS 里的 antibot 线索")
    r = s.get(f"{BASE}/?pagename=checkout", timeout=50)
    if r.status_code != 200:
        r = s.get(f"{BASE}/checkout/", timeout=50)
    print("  checkout page:", r.status_code, len(r.text))
    h = r.text
    for kw in ["antibot", "doctempl_antibot", "turnstile", "recaptcha",
               "hcaptcha", "token", "bot"]:
        n = len(re.findall(kw, h, re.I))
        if n:
            print(f"  '{kw}' -> {n}")
    # 找所有自定义 ajax action
    acts = sorted(set(re.findall(r'"(?:action)"\s*:\s*"([a-z_]{5,40})"', h)))
    print("  ajax actions:", acts[:20])
    # 插件路径
    plugs = sorted(set(re.findall(r"/wp-content/plugins/([a-z0-9\-_]+)/", h)))
    print("  plugins:", plugs[:15])


if __name__ == "__main__":
    main()