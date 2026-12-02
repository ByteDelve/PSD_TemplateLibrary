#!/usr/bin/env python3
"""roposh_debug.py —— 单产品调试：看 order-received 页真实结构"""
import json
import re
import random
import string
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://roposh.com"


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def main():
    z = json.loads(open("zero_roposh.json").read())
    target = z[0]
    print("产品:", target["id"], target["name"][:60], "vids:", target["vids"])

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    email = f"zz{rand(10)}@mailinator.com"
    s.get(f"{BASE}/my-account/", timeout=50)
    s.post(f"{BASE}/my-account/", data={
        "email": email, "password": "Str0ng!x" + rand(6),
        "_wp_http_referer": "/my-account/", "register": "Register"},
        timeout=50, headers={"Referer": f"{BASE}/my-account/"})
    print("email:", email)

    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    hdr = {"Content-Type": "application/json",
           "Nonce": r.headers.get("Nonce") or "",
           "Cart-Token": r.headers.get("Cart-Token") or "",
           "Origin": BASE, "Referer": f"{BASE}/"}
    vid = (target["vids"] or [target["id"]])[0]
    r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
               json={"id": vid, "quantity": 1}, headers=hdr, timeout=45)
    print("add:", r.status_code, r.text[:100])
    hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]

    r = s.post(f"{BASE}/wp-json/wc/store/checkout", json={
        "billing_address": {"first_name": "T", "last_name": "U",
                            "address_1": "1 St", "city": "C", "state": "",
                            "postcode": "00000", "country": "US",
                            "email": email, "phone": "000"},
        "shipping_address": {"first_name": "T", "last_name": "U",
                             "address_1": "1 St", "city": "C", "state": "",
                             "postcode": "00000", "country": "US"}},
        headers=hdr, timeout=70)
    print("checkout:", r.status_code)
    j = r.json()
    print("  order_id:", j.get("order_id"), "status:", j.get("status"),
          "key:", j.get("order_key"))
    print("  payment_result:", json.dumps(j.get("payment_result"), ensure_ascii=False)[:200])

    # 抓 order-received
    for u in [f"{BASE}/checkout/order-received/{j.get('order_id')}/?key={j.get('order_key')}",
              j.get("payment_result", {}).get("redirect_url", "")]:
        if not u:
            continue
        rr = s.get(u, timeout=60)
        print(f"\n{u[-70:]} -> {rr.status_code} len={len(rr.text)}")
        if rr.status_code != 200:
            continue
        h = rr.text
        open("roposh_order.html", "w", encoding="utf-8").write(h)
        # 所有链接
        links = sorted(set(re.findall(r'href="([^"]+)"', h)))
        dl = [l for l in links if re.search(r"download|\.zip|\.psd|\.pdf", l, re.I)]
        print(f"  链接 {len(links)}，下载相关 {len(dl)}")
        for d in dl[:10]:
            print("     ", d[:130].replace("&amp;", "&"))
        for kw in ["order-downloads", "download", "Download", "my-account"]:
            n = len(re.findall(kw, h, re.I))
            if n:
                print(f"  '{kw}' -> {n}")


if __name__ == "__main__":
    main()