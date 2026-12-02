#!/usr/bin/env python3
"""one_site_debug.py —— 单站调试：找出 order-received 的真实路径"""
import json
import random
import re
import string
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "https://shotempl.cc"
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    r = s.get(f"{base}/wp-json/wc/store/products?per_page=60&orderby=price&order=asc",
              timeout=50)
    items = r.json()
    zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
    # 优先 KYC
    kyc = [x for x in zero if re.search(r"passport|licen|driv|visa|id card", x["name"], re.I)]
    target = (kyc or zero)[0]
    print("目标:", target["id"], target["name"][:55], "type:", target["type"],
          "variations:", [v["id"] for v in (target.get("variations") or [])])
    print("  is_purchasable:", target.get("is_purchasable"))

    email = f"db{rand(10)}@mailinator.com"
    s.get(f"{base}/my-account/", timeout=50)
    s.post(f"{base}/my-account/", data={"email": email, "password": "Str0ng!x" + rand(6),
                                        "_wp_http_referer": "/my-account/",
                                        "register": "Register"},
           timeout=50, headers={"Referer": f"{base}/my-account/"})

    r = s.get(f"{base}/wp-json/wc/store/cart", timeout=45)
    hdr = {"Content-Type": "application/json",
           "Nonce": r.headers.get("Nonce") or "",
           "Cart-Token": r.headers.get("Cart-Token") or "",
           "Origin": base, "Referer": f"{base}/"}
    vid = (target.get("variations") or [{}])[0].get("id") or target["id"]
    r = s.post(f"{base}/wp-json/wc/store/cart/add-item",
               json={"id": vid, "quantity": 1}, headers=hdr, timeout=50)
    print("add:", r.status_code, r.text[:120])
    hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
    hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]

    r = s.post(f"{base}/wp-json/wc/store/checkout", json={
        "billing_address": {"first_name": "T", "last_name": "U", "address_1": "1 St",
                            "city": "C", "state": "", "postcode": "00000",
                            "country": "US", "email": email, "phone": "000"},
        "shipping_address": {"first_name": "T", "last_name": "U", "address_1": "1 St",
                             "city": "C", "state": "", "postcode": "00000",
                             "country": "US"}}, headers=hdr, timeout=70)
    print("checkout:", r.status_code, r.text[:220])
    if r.status_code not in (200, 201):
        return
    j = r.json()
    print("  order:", j.get("order_id"), "status:", j.get("status"))
    pr = (j.get("payment_result") or {}).get("redirect_url") or ""
    print("  redirect:", pr[:100])

    for u in [pr,
              f"{base}/checkout/order-received/{j.get('order_id')}/?key={j.get('order_key')}",
              f"{base}/checkoutpage/order-received/{j.get('order_id')}/?key={j.get('order_key')}"]:
        if not u:
            continue
        rr = s.get(u, timeout=70)
        dl = re.findall(r'([^"\']*download_file=\d+[^"\']*)', rr.text or "")
        print(f"  {u[-60:]}: {rr.status_code} len={len(rr.text or '')} dl={len(dl)}")
        if dl:
            print("     ★", dl[0][:110].replace("&amp;", "&"))
            return


if __name__ == "__main__":
    main()