#!/usr/bin/env python3
"""
vendor_zerocheck.py —— 对候选站批量检测：WooCommerce + 是否有 $0 的 KYC 类产品
对命中的站，直接跑 $0 结账拿下载链接。
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

VENDORS = ["passport-psd.com", "idket.net", "docsstock.com", "roposh.com",
           "pixentry.com", "quickedit.is", "documentsstudio.com", "psdhd.com",
           "idprolab.com", "driverlicensetemplate.com"]

KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|national id|visa|"
                 r"residence|birth|diploma|ssn|bank|statement|bill", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}

    for h in VENDORS:
        base = f"https://{h}"
        print(f"\n=== {h}")
        rec = {}
        try:
            r = s.get(f"{base}/wp-json/wc/store/products?per_page=50"
                      f"&orderby=price&order=asc", timeout=50)
        except Exception as e:
            print(f"  不可达 {type(e).__name__}")
            out[h] = {"status": "down"}
            continue
        if r.status_code != 200:
            print(f"  非 WooCommerce ({r.status_code})")
            out[h] = {"status": r.status_code}
            continue

        items = r.json()
        total = r.headers.get("x-wp-total")
        zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
        zero_kyc = [x for x in zero if KYC.search(x["name"])]
        print(f"  产品总数={total}  本页$0={len(zero)}  其中KYC类={len(zero_kyc)}")
        rec = {"total": total, "zero": len(zero), "zero_kyc": len(zero_kyc),
               "samples": [x["name"][:60] for x in zero_kyc[:6]]}
        for n in rec["samples"]:
            print(f"     · {n}")

        # 有 KYC 类 $0 就试结账
        if zero_kyc:
            x = zero_kyc[0]
            vids = [v["id"] for v in (x.get("variations") or [])] or [x["id"]]
            try:
                r2 = s.get(f"{base}/wp-json/wc/store/cart", timeout=45)
                hdr = {"Content-Type": "application/json",
                       "Nonce": r2.headers.get("Nonce") or "",
                       "Cart-Token": r2.headers.get("Cart-Token") or "",
                       "Origin": base, "Referer": f"{base}/"}
                r2 = s.post(f"{base}/wp-json/wc/store/cart/add-item",
                            json={"id": vids[0], "quantity": 1}, headers=hdr, timeout=45)
                hdr["Nonce"] = r2.headers.get("Nonce") or hdr["Nonce"]
                hdr["Cart-Token"] = r2.headers.get("Cart-Token") or hdr["Cart-Token"]
                r2 = s.post(f"{base}/wp-json/wc/store/checkout", json={
                    "billing_address": {"first_name": "T", "last_name": "U",
                                        "address_1": "1 St", "city": "C", "state": "",
                                        "postcode": "00000", "country": "US",
                                        "email": "t@example.com", "phone": "000"},
                    "shipping_address": {"first_name": "T", "last_name": "U",
                                         "address_1": "1 St", "city": "C", "state": "",
                                         "postcode": "00000", "country": "US"}},
                    headers=hdr, timeout=60)
                ok = r2.status_code in (200, 201)
                rec["checkout"] = r2.status_code
                print(f"  ★ checkout {r2.status_code} {'' if ok else r2.text[:90]}")
            except Exception as e:
                rec["checkout"] = f"ERR {type(e).__name__}"
                print(f"  checkout ERR {type(e).__name__}")
        out[h] = rec
        time.sleep(2)

    json.dump(out, open("vendor_zero.json", "w"), ensure_ascii=False, indent=1)
    print("\n===== 汇总（有 $0 KYC 且能结账的）")
    for k, v in out.items():
        if v.get("zero_kyc"):
            print(f"  {k:28s} $0KYC={v['zero_kyc']:>3} checkout={v.get('checkout')}")


if __name__ == "__main__":
    main()