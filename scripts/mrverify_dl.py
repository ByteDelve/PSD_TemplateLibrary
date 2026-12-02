#!/usr/bin/env python3
"""mrverify_dl.py —— 拿 mr-verify.net 的 $0 产品下载链接"""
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

    print("### 1. 产品页 %d" % pid)
    r = s.get(f"{BASE}/?p={pid}", timeout=50)
    print(f"  {r.status_code} len={len(r.text)}")
    h = r.text
    for pat in ["download", r"\.zip", r"\.psd", "add-to-cart", "woocommerce"]:
        print(f"  '{pat}' -> {len(re.findall(pat, h, re.I))}")
    # 找产品链接
    m = re.search(r'href="([^"]*/product/[^"]*)"', h)
    if m:
        print("  产品页:", m.group(1)[:90])

    print("\n### 2. 加购 + 结账（$0）")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    nonce = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    print(f"  cart {r.status_code} nonce={nonce[:12]}")
    hdr = {"Content-Type": "application/json", "Nonce": nonce,
           "Cart-Token": tok, "Origin": BASE, "Referer": f"{BASE}/"}

    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": pid, "quantity": 1}, headers=hdr, timeout=45)
    print(f"  add-item {r.status_code}")
    if r.status_code in (200, 201):
        hdr["Nonce"] = r.headers.get("Nonce") or nonce
        hdr["Cart-Token"] = r.headers.get("Cart-Token") or tok
        j = r.json()
        print("  total:", j.get("totals", {}).get("total_price"),
              "items:", len(j.get("items", [])))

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
        print("  ", r.text[:400])
        for pat in ["download", r"\.zip", r"\.psd"]:
            n = len(re.findall(pat, r.text, re.I))
            if n:
                print(f"  '{pat}' 命中 {n}")
    else:
        print("  ", r.text[:300])


if __name__ == "__main__":
    main()