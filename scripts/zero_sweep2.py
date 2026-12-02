import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

# 还没测过 $0 结算的站点
CANDIDATES = [
    "https://mehran-system.ir",
    "https://idket.net",
    "https://pixentry.com",
    "https://passport-psd.com",
    "https://docsstock.com",
    "https://driverlicensetemplate.com",
    "https://www.psdhd.com",
    "https://quickedit.is",
    "https://documentsstudio.com",
    "https://idprolab.com",
    "https://allpsdtemplates.com",
    "https://roposh.com",
    "https://mr-verify.net",
]

KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|visa|ssn|"
                 r"residence|birth", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in CANDIDATES:
        print(f"\n=== {base}")
        # 找 $0 且 KYC 类、可购买
        best = []
        page = 1
        while page <= 6:
            try:
                r = s.get(f"{base}/wp-json/wc/store/products?per_page=100"
                          f"&page={page}&orderby=price&order=asc", timeout=60)
            except Exception as e:
                print("  ERR", type(e).__name__); break
            if r.status_code != 200:
                if page == 1:
                    print("  非WC", r.status_code)
                break
            try:
                items = r.json()
            except Exception:
                break
            if not items:
                break
            for x in items:
                if x["prices"]["price"] not in ("0", "0.00", 0):
                    continue
                if not KYC.search(x["name"]):
                    continue
                if not x.get("is_purchasable", True) or x.get("type") == "external":
                    continue
                best.append(x)
            # 价格升序，遇到非0就可以停
            if all(float(x["prices"]["price"] or 0) > 0 for x in items):
                break
            page += 1
            time.sleep(0.5)

        print(f"  $0 可购 KYC: {len(best)}")
        if not best:
            continue

        # 取第一个试 $0 结账
        x = best[0]
        vids = [v["id"] for v in (x.get("variations") or [])] or [x["id"]]
        print(f"  试: {x['name'][:54]}  type={x['type']}")
        try:
            r = s.get(f"{base}/wp-json/wc/store/cart", timeout=45)
            hdr = {"Content-Type": "application/json",
                   "Nonce": r.headers.get("Nonce") or "",
                   "Cart-Token": r.headers.get("Cart-Token") or "",
                   "Origin": base, "Referer": base + "/"}
            r = s.post(f"{base}/wp-json/wc/store/cart/add-item",
                       json={"id": vids[0], "quantity": 1}, headers=hdr, timeout=50)
            print(f"     add: {r.status_code}")
            if r.status_code not in (200, 201):
                print("     ", r.text[:120]); continue
            hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
            hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]
            tot = r.json().get("totals", {}).get("total_price")
            print(f"     total: {tot}")
            r = s.post(f"{base}/wp-json/wc/store/checkout", json={
                "billing_address": {"first_name": "T", "last_name": "U",
                                    "address_1": "1 St", "city": "C", "state": "",
                                    "postcode": "00000", "country": "US",
                                    "email": "t@example.com", "phone": "000"},
                "shipping_address": {"first_name": "T", "last_name": "U",
                                     "address_1": "1 St", "city": "C", "state": "",
                                     "postcode": "00000", "country": "US"}},
                headers=hdr, timeout=70)
            print(f"     checkout: {r.status_code} {r.text[:110]}")
        except Exception as e:
            print("     ERR", type(e).__name__, str(e)[:60])
        time.sleep(2)


if __name__ == "__main__":
    main()