#!/usr/bin/env python3
"""mrverify_var.py —— 处理变体产品，走 $0 结账"""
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
    pid = 26892

    print("### 产品变体信息")
    r = s.get(f"{BASE}/wp-json/wc/store/products/{pid}", timeout=45)
    j = r.json()
    print("  type:", j.get("type"))
    print("  variations:", [v.get("id") for v in (j.get("variations") or [])][:10])
    for a in j.get("attributes") or []:
        print(f"  attr {a.get('name')}: {[t.get('name') or t.get('slug') for t in (a.get('terms') or [])]}")

    vars_ = j.get("variations") or []
    if not vars_:
        print("  无变体"); return
    vid = vars_[0]["id"]

    print(f"\n### 用变体 {vid} 加购")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    nonce = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    hdr = {"Content-Type": "application/json", "Nonce": nonce,
           "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}

    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": vid, "quantity": 1}, headers=hdr, timeout=45)
    print(f"  add-item {r.status_code} {r.text[:200]}")

    if r.status_code in (200, 201):
        hdr["Nonce"] = r.headers.get("Nonce") or nonce
        hdr["Cart-Token"] = r.headers.get("Cart-Token") or tok
        jj = r.json()
        print("  total:", jj.get("totals", {}).get("total_price"))

        body = {
            "billing_address": {"first_name": "T", "last_name": "U",
                                "address_1": "1 St", "city": "C", "state": "",
                                "postcode": "00000", "country": "US",
                                "email": "t@example.com", "phone": "000"},
            "shipping_address": {"first_name": "T", "last_name": "U",
                                 "address_1": "1 St", "city": "C", "state": "",
                                 "postcode": "00000", "country": "US"},
            "payment_method": "cod",
        }
        r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=body, headers=hdr, timeout=60)
        print(f"  checkout {r.status_code}")
        print("  ", r.text[:500])


if __name__ == "__main__":
    main()