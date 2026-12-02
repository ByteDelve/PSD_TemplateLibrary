#!/usr/bin/env python3
"""mrverify_pay.py —— 找可用支付方式并完成 $0 结账"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    vid = 203081

    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    nonce = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    hdr = {"Content-Type": "application/json", "Nonce": nonce,
           "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}

    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": vid, "quantity": 1}, headers=hdr, timeout=45)
    print("add-item", r.status_code)
    if r.status_code not in (200, 201):
        print(r.text[:200]); return
    hdr["Nonce"] = r.headers.get("Nonce") or nonce
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or tok

    # 支付方式列表
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45, headers=hdr)
    cart = r.json()
    print("total:", cart.get("totals", {}).get("total_price"))
    print("payment methods:", json.dumps(cart.get("payment_methods"), ensure_ascii=False)[:400])

    # 需要 nonce for checkout
    r2 = s.get(f"{BASE}/wp-json/wc/store/checkout", timeout=45, headers=hdr)
    print("checkout GET:", r2.status_code, r2.text[:200])

    body = {
        "billing_address": {"first_name": "T", "last_name": "U",
                            "address_1": "1 St", "city": "C", "state": "",
                            "postcode": "00000", "country": "US",
                            "email": "t@example.com", "phone": "000"},
        "shipping_address": {"first_name": "T", "last_name": "U",
                             "address_1": "1 St", "city": "C", "state": "",
                             "postcode": "00000", "country": "US"},
    }
    # 试每个支付方式
    for pm in ["", "bacs", "cheque", "cod", "paypal", "stripe", "ppcp-gateway",
               "woocommerce_payments", "free_checkout"]:
        b = dict(body)
        if pm:
            b["payment_method"] = pm
        r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=b, headers=hdr, timeout=60)
        print(f"  pm={pm or '(none)':20s} -> {r.status_code} {r.text[:130]}")
        if r.status_code in (200, 201):
            print("  ★ SUCCESS")
            print(r.text[:800])
            break
        time.sleep(1)


if __name__ == "__main__":
    main()