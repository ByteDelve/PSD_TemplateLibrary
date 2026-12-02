#!/usr/bin/env python3
"""
wc_register.py —— 注册账号 → 登录 → $0 下单 → 取下载链接
"""
import json
import random
import re
import string
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"


def rand(n=10):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    email = f"mv{rand(8)}@mailinator.com"
    pwd = "Str0ng!" + rand(8)

    print("### 1. 注册页")
    r = s.get(f"{BASE}/my-account/", timeout=50)
    print(f"  {r.status_code} len={len(r.text)}")
    h = r.text
    reg = "register" in h.lower()
    print("  有注册表单:", reg)
    m = re.search(r'name="woocommerce-register-nonce" value="([^"]+)"', h)
    nonce = m.group(1) if m else ""
    print("  register nonce:", nonce[:16])

    print("\n### 2. 提交注册")
    data = {
        "email": email, "password": pwd,
        "woocommerce-register-nonce": nonce,
        "_wp_http_referer": "/my-account/",
        "register": "Register",
    }
    r = s.post(f"{BASE}/my-account/", data=data, timeout=50,
               headers={"Referer": f"{BASE}/my-account/"})
    print(f"  {r.status_code} len={len(r.text)}")
    ok = ("log-out" in r.text or "logout" in r.text.lower()
          or "dashboard" in r.text.lower() or "orders" in r.text.lower())
    print("  登录态:", ok, "| email:", email)
    if not ok:
        err = re.findall(r'woocommerce-error[^>]*>(.*?)</ul>', r.text, re.S)
        if err:
            print("  错误:", re.sub(r"<[^>]+>", " ", err[0])[:200])
        return

    print("\n### 3. 加购 + $0 结账")
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    nonce2 = r.headers.get("Nonce") or ""
    tok = r.headers.get("Cart-Token") or ""
    hdr = {"Content-Type": "application/json", "Nonce": nonce2, "Cart-Token": tok,
           "Origin": BASE, "Referer": f"{BASE}/"}

    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": 203081, "quantity": 1}, headers=hdr, timeout=45)
    print("  add-item", r.status_code)
    if r.status_code not in (200, 201):
        print("  ", r.text[:200]); return
    hdr["Nonce"] = r.headers.get("Nonce") or nonce2
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or tok

    body = {
        "billing_address": {"first_name": "T", "last_name": "U",
                            "address_1": "1 St", "city": "C", "state": "",
                            "postcode": "00000", "country": "US",
                            "email": email, "phone": "000"},
        "shipping_address": {"first_name": "T", "last_name": "U",
                             "address_1": "1 St", "city": "C", "state": "",
                             "postcode": "00000", "country": "US"},
    }
    r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=body, headers=hdr, timeout=60)
    print("  checkout", r.status_code)
    if r.status_code not in (200, 201):
        print("  ", r.text[:300]); return
    j = r.json()
    oid = j.get("order_id")
    print(f"  order_id={oid} status={j.get('status')}")

    print("\n### 4. 取下载")
    rr = s.get(f"{BASE}/wp-json/wc/store/order/{oid}", timeout=45, headers=hdr)
    print(f"  order API {rr.status_code}")
    txt = rr.text
    if rr.status_code == 200:
        print("  ", txt[:400])

    for u in [f"{BASE}/my-account/downloads/", f"{BASE}/my-account/orders/"]:
        rr = s.get(u, timeout=50)
        dls = sorted(set(re.findall(r'href="([^"]*(?:download_file|\.zip|\.psd)[^"]*)"', rr.text, re.I)))
        print(f"  {u[-30:]}: {rr.status_code} 下载链接 {len(dls)}")
        for d in dls[:5]:
            print("     ", d[:140].replace("&amp;", "&"))


if __name__ == "__main__":
    main()