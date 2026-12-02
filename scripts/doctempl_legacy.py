#!/usr/bin/env python3
"""
doctempl_legacy.py —— 试经典 AJAX 结账端点，绕开 Store API 的 antibot

路径：
  A. /?wc-ajax=checkout   （WooCommerce 经典结账，很多反爬只盯 Store API）
  B. /checkout/ POST       （表单提交）
  C. /?wc-ajax=add_to_cart + checkout
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://doctempl.cc"
PID = 25316


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### A. 经典 add_to_cart")
    r = s.get(f"{BASE}/?wc-ajax=add_to_cart&product_id={PID}&quantity=1",
              headers={"Referer": f"{BASE}/", "X-Requested-With": "XMLHttpRequest"},
              timeout=45)
    print(f"  {r.status_code} {r.text[:200]}")

    print("\n### B. 取 checkout 页 nonce")
    r = s.get(f"{BASE}/checkout/", timeout=50)
    print(f"  {r.status_code} len={len(r.text)}")
    h = r.text
    nonce = ""
    for pat in [r'name="woocommerce-process-checkout-nonce"\s+value="([^"]+)"',
                r'"update_order_review_nonce":"([^"]+)"',
                r'"checkout_nonce":"([^"]+)"',
                r'woocommerce-process-checkout-nonce[^>]*value="([^"]+)"']:
        m = re.search(pat, h)
        if m:
            nonce = m.group(1); break
    print("  checkout nonce:", nonce[:20] or "(未找到)")

    # 商品已在购物车？
    r = s.get(f"{BASE}/?wc-ajax=get_refreshed_fragments", timeout=45,
              headers={"X-Requested-With": "XMLHttpRequest"})
    print(f"  fragments {r.status_code} len={len(r.text)}")

    print("\n### C. POST 经典结账")
    data = {
        "billing_first_name": "T", "billing_last_name": "U",
        "billing_address_1": "1 St", "billing_city": "C",
        "billing_postcode": "00000", "billing_country": "US",
        "billing_email": "t@example.com", "billing_phone": "000",
        "shipping_first_name": "T", "shipping_last_name": "U",
        "shipping_address_1": "1 St", "shipping_city": "C",
        "shipping_postcode": "00000", "shipping_country": "US",
        "payment_method": "", "terms": "on",
        "woocommerce-process-checkout-nonce": nonce,
        "_wp_http_referer": "/checkout/",
    }
    r = s.post(f"{BASE}/?wc-ajax=checkout", data=data, timeout=60,
               headers={"Referer": f"{BASE}/checkout/",
                        "X-Requested-With": "XMLHttpRequest"})
    print(f"  {r.status_code} {r.text[:400]}")

    if r.status_code == 200:
        try:
            j = r.json()
            print("  result:", j.get("result"), "redirect:", (j.get("redirect") or "")[:80])
        except Exception:
            pass

    print("\n### D. 空 payment_method 的 Store API 再试（换 session）")
    s2 = curl_ffi_new()
    if s2:
        r = s2.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
        hdr = {"Content-Type": "application/json",
               "Nonce": r.headers.get("Nonce") or "",
               "Cart-Token": r.headers.get("Cart-Token") or "",
               "Origin": BASE, "Referer": f"{BASE}/"}
        r = s2.post(f"{BASE}/wp-json/wc/store/cart/add-item",
                    json={"id": PID, "quantity": 1}, headers=hdr, timeout=45)
        hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
        hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]
        r = s2.post(f"{BASE}/wp-json/wc/store/checkout", json={
            "billing_address": {"first_name": "T", "last_name": "U",
                                "address_1": "1 St", "city": "C", "state": "",
                                "postcode": "00000", "country": "US",
                                "email": "t2@example.com", "phone": "000"},
            "shipping_address": {"first_name": "T", "last_name": "U",
                                 "address_1": "1 St", "city": "C", "state": "",
                                 "postcode": "00000", "country": "US"}},
            headers=hdr, timeout=60)
        print(f"  {r.status_code} {r.text[:200]}")


def curl_ffi_new():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


if __name__ == "__main__":
    main()