#!/usr/bin/env python3
"""wc_order_full.py —— 完整导出订单 JSON，找 download 相关字段"""
import json
import re
import random
import string
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    email = f"mv{rand(8)}@mailinator.com"

    # 注册（404 页面其实带表单，直接提交）
    r = s.get(f"{BASE}/my-account/", timeout=50)
    data = {"email": email, "password": "Str0ng!x" + rand(6),
            "_wp_http_referer": "/my-account/", "register": "Register"}
    s.post(f"{BASE}/my-account/", data=data, timeout=50,
           headers={"Referer": f"{BASE}/my-account/"})
    print("registered:", email)

    # 加购 + 结账
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    hdr = {"Content-Type": "application/json",
           "Nonce": r.headers.get("Nonce") or "",
           "Cart-Token": r.headers.get("Cart-Token") or "",
           "Origin": BASE, "Referer": f"{BASE}/"}
    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": 203081, "quantity": 1}, headers=hdr, timeout=45)
    hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]

    body = {"billing_address": {"first_name": "T", "last_name": "U",
                                "address_1": "1 St", "city": "C", "state": "",
                                "postcode": "00000", "country": "US",
                                "email": email, "phone": "000"},
            "shipping_address": {"first_name": "T", "last_name": "U",
                                 "address_1": "1 St", "city": "C", "state": "",
                                 "postcode": "00000", "country": "US"}}
    r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=body, headers=hdr, timeout=60)
    oid = r.json()["order_id"]
    print("order:", oid)

    rr = s.get(f"{BASE}/wp-json/wc/store/order/{oid}", timeout=45, headers=hdr)
    j = rr.json()
    print("\n=== 订单 JSON keys:", list(j.keys()))
    print("\n=== items[0] keys:", list(j["items"][0].keys()))
    print(json.dumps(j, ensure_ascii=False, indent=1)[:3000])

    open(f"order_{oid}.json", "w", encoding="utf-8").write(
        json.dumps(j, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()