import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://pretempl.cc", "https://psdrepo.com"]

KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|national id|visa|"
                 r"residence|birth|diploma|ssn|bank|statement|bill|photolook", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in SITES:
        print(f"\n=== {base}")
        try:
            r = s.get(base + "/", timeout=45)
        except Exception as e:
            print("  不可达", type(e).__name__); continue
        m = re.search(r"<title>(.*?)</title>", r.text, re.S)
        print(f"  {r.status_code} len={len(r.text)} {(re.sub(chr(10),' ',m.group(1)).strip() if m else '')[:50]}")

        r2 = s.get(f"{base}/wp-json/wc/store/products?per_page=60"
                   f"&orderby=price&order=asc", timeout=50)
        if r2.status_code != 200:
            print("  非 WooCommerce:", r2.status_code); continue
        try:
            items = r2.json()
        except Exception:
            print("  非 JSON"); continue
        total = r2.headers.get("x-wp-total")
        zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
        zkyc = [x for x in zero if KYC.search(x["name"])]
        purch = [x for x in zkyc if x.get("is_purchasable", True) and x.get("type") != "external"]
        print(f"  总={total} 本页$0={len(zero)} $0KYC={len(zkyc)} 可购={len(purch)}")
        for x in purch[:8]:
            print(f"     · {x['name'][:62]}")
        json.dump({"base": base, "total": total,
                   "ids": [x["id"] for x in purch]},
                  open(f"zero_{base.split('//')[1].split('.')[0]}.json", "w"), indent=1)
        time.sleep(2)


if __name__ == "__main__":
    main()