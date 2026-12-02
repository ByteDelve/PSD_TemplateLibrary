#!/usr/bin/env python3
"""doctempl_probe2.py —— 变体测试：支付方式 / 国家 / 产品"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://doctempl.cc"


def setup(pid):
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    hdr = {"Content-Type": "application/json",
           "Nonce": r.headers.get("Nonce") or "",
           "Cart-Token": r.headers.get("Cart-Token") or "",
           "Origin": BASE, "Referer": f"{BASE}/"}
    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": pid, "quantity": 1}, headers=hdr, timeout=45)
    hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]
    return s, hdr


def main():
    print("### 支付方式列表")
    s, hdr = setup(25316)
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45, headers=hdr)
    cart = r.json()
    print("  totals:", cart.get("totals", {}).get("total_price"))
    print("  payment_methods:", json.dumps(cart.get("payment_methods"), ensure_ascii=False)[:300])

    print("\n### 变体测试")
    cases = [
        ("paymethod=btcpaygf_default", {"payment_method": "btcpaygf_default"}, "US"),
        ("paymethod=digages", {"payment_method": "digages_direct_payments"}, "US"),
        ("country=CN", {}, "CN"),
        ("country=GB", {}, "GB"),
        ("country=DE", {}, "DE"),
    ]
    for label, extra, country in cases:
        s, hdr = setup(25316)
        body = {"billing_address": {"first_name": "T", "last_name": "U",
                                    "address_1": "1 St", "city": "C", "state": "",
                                    "postcode": "00000", "country": country,
                                    "email": "t@example.com", "phone": "000"},
                "shipping_address": {"first_name": "T", "last_name": "U",
                                     "address_1": "1 St", "city": "C", "state": "",
                                     "postcode": "00000", "country": country}}
        body.update(extra)
        r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=body, headers=hdr, timeout=60)
        print(f"  {label:32s} -> {r.status_code} {r.text[:110]}")
        time.sleep(1.5)

    print("\n### 不同产品（是否个别产品放行）")
    for pid in [25316, 25317, 25318]:
        s, hdr = setup(pid)
        r = s.post(f"{BASE}/wp-json/wc/store/checkout", json={
            "billing_address": {"first_name": "T", "last_name": "U",
                                "address_1": "1 St", "city": "C", "state": "",
                                "postcode": "00000", "country": "US",
                                "email": "t@example.com", "phone": "000"},
            "shipping_address": {"first_name": "T", "last_name": "U",
                                 "address_1": "1 St", "city": "C", "state": "",
                                 "postcode": "00000", "country": "US"}},
            headers=hdr, timeout=60)
        print(f"  pid={pid} -> {r.status_code} {r.text[:100]}")
        time.sleep(1.5)


if __name__ == "__main__":
    main()