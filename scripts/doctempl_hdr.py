#!/usr/bin/env python3
"""doctempl_hdr.py —— 检查 Store API 要求的 header 名与非ce来源"""
import json
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://doctempl.cc"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### cart 响应全部 header")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    for k, v in r.headers.items():
        if any(x in k.lower() for x in ("nonce", "cart", "token", "wc", "store")):
            print(f"  {k}: {v}")

    print("\n### 对比 mr-verify.net 的 header")
    s2 = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r2 = s2.get("https://mr-verify.net/wp-json/wc/store/cart", timeout=45)
    for k, v in r2.headers.items():
        if any(x in k.lower() for x in ("nonce", "cart", "token", "wc", "store")):
            print(f"  {k}: {v}")

    print("\n### 用 X-WC-Store-API-Nonce 试 doctempl")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    nonce = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    hdr = {"Content-Type": "application/json",
           "X-WC-Store-API-Nonce": nonce, "Nonce": nonce,
           "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}
    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": 25316, "quantity": 1}, headers=hdr, timeout=45)
    print("  add:", r.status_code)
    hdr["Nonce"] = r.headers.get("Nonce") or nonce
    hdr["X-WC-Store-API-Nonce"] = hdr["Nonce"]
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or tok
    r = s.post(f"{BASE}/wp-json/wc/store/checkout", json={
        "billing_address": {"first_name": "T", "last_name": "U",
                            "address_1": "1 St", "city": "C", "state": "",
                            "postcode": "00000", "country": "US",
                            "email": "t@example.com", "phone": "000"},
        "shipping_address": {"first_name": "T", "last_name": "U",
                             "address_1": "1 St", "city": "C", "state": "",
                             "postcode": "00000", "country": "US"}},
        headers=hdr, timeout=60)
    print("  checkout:", r.status_code, r.text[:150])

    print("\n### 检查是否 IP 段拦截：请求 /wp-json/ 看是否有特殊提示")
    r = s.get(f"{BASE}/wp-json/wc/store/products?per_page=1", timeout=45)
    print("  products:", r.status_code)
    r = s.get(f"{BASE}/checkout/", timeout=45)
    print("  checkout page:", r.status_code, "len", len(r.text))


if __name__ == "__main__":
    main()