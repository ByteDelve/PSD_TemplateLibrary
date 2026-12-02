#!/usr/bin/env python3
"""wc_checkout.py —— 用 WooCommerce Store API 走 $0 结账，拿下载权限

流程：
  1. GET  /wp-json/wc/store/cart          取 cart_token (Nonce)
  2. POST /wp-json/wc/store/cart/add-item 加购（price=0 产品）
  3. POST /wp-json/wc/store/checkout      结账（总额 0，无需支付）
  4. 从订单/账户里取 downloadable 链接
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "https://doctempl.cc"
    pid = sys.argv[2] if len(sys.argv) > 2 else "25316"

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### 1. 取 cart")
    r = s.get(f"{base}/wp-json/wc/store/cart", timeout=45)
    print("  ", r.status_code, r.text[:150])
    nonce = r.headers.get("Nonce") or r.headers.get("nonce") or ""
    cart_token = r.headers.get("Cart-Token") or ""
    print("  nonce:", nonce[:20], " cart-token:", cart_token[:24])

    hdr = {
        "Content-Type": "application/json",
        "Nonce": nonce,
        "Cart-Token": cart_token,
        "Origin": base,
        "Referer": f"{base}/",
    }

    print("\n### 2. 加购")
    r = s.post(f"{base}/wp-json/wc/store/cart/add-item",
               json={"id": int(pid), "quantity": 1}, headers=hdr, timeout=45)
    print("  ", r.status_code, r.text[:300])
    nonce = r.headers.get("Nonce") or nonce
    cart_token = r.headers.get("Cart-Token") or cart_token
    hdr["Nonce"] = nonce
    hdr["Cart-Token"] = cart_token

    if r.status_code == 200:
        try:
            j = r.json()
            print("  items:", len(j.get("items", [])),
                  " total:", j.get("totals", {}).get("total_price"))
        except Exception:
            pass

    print("\n### 3. 结账")
    body = {
        "billing_address": {
            "first_name": "Test", "last_name": "User",
            "address_1": "1 Test St", "city": "Test", "state": "",
            "postcode": "00000", "country": "US",
            "email": "test@example.com", "phone": "0000000000",
        },
        "shipping_address": {
            "first_name": "Test", "last_name": "User",
            "address_1": "1 Test St", "city": "Test", "state": "",
            "postcode": "00000", "country": "US",
        },
        "payment_method": "cod",
    }
    r = s.post(f"{base}/wp-json/wc/store/checkout", json=body, headers=hdr, timeout=60)
    print("  ", r.status_code)
    print("  ", r.text[:600])

    # 检查是否出现下载链接
    for pat in [r"download_file", r"\.zip", r"\.psd", r"order-received"]:
        n = len(re.findall(pat, r.text, re.I))
        if n:
            print(f"  '{pat}' 命中 {n}")


if __name__ == "__main__":
    main()