import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

BASE = "https://allpsdtemplates.com"
KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|national id|visa|"
                 r"residence|birth|diploma|ssn|bank|statement|bill", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    r = s.get(BASE + "/", timeout=45)
    m = re.search(r"<title>(.*?)</title>", r.text, re.S)
    print(f"{r.status_code} len={len(r.text)} | {(re.sub(chr(10),' ',m.group(1)).strip() if m else '')[:70]}")

    for k in ["woocommerce", "wp-content", "shopify", "opencart", "route=product"]:
        n = r.text.lower().count(k)
        if n:
            print(f"  {k}: {n}")

    print("\n### Store API")
    r2 = s.get(f"{BASE}/wp-json/wc/store/products?per_page=1", timeout=50)
    print("  wc/store:", r2.status_code, "total:", r2.headers.get("x-wp-total"))

    if r2.status_code == 200:
        r3 = s.get(f"{BASE}/wp-json/wc/store/products?per_page=100"
                   f"&orderby=price&order=asc", timeout=50)
        if r3.status_code == 200:
            items = r3.json()
            total = r3.headers.get("x-wp-total")
            zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
            zkyc = [x for x in zero if KYC.search(x["name"])]
            print(f"  总={total} 本页$0={len(zero)} $0KYC={len(zkyc)}")
            for x in zkyc[:10]:
                print(f"     · {x['name'][:64]}  purchasable={x.get('is_purchasable')}")
            prices = [float(x["prices"]["price"]) for x in items if x["prices"]["price"]]
            if prices:
                print(f"  价格区间 {min(prices)}~{max(prices)}")
            json.dump({"ids": [x["id"] for x in zkyc]},
                      open("zero_allpsd.json", "w"), indent=1)

    print("\n### 分类页")
    r4 = s.get(f"{BASE}/passport-id-driving-license/", timeout=50)
    print("  category page:", r4.status_code, len(r4.text))
    links = sorted(set(re.findall(r'href="([^"]+)"', r4.text)))
    prod = [l for l in links if "/product" in l or "download" in l.lower()]
    for p in prod[:12]:
        print("   ", p[:110])


if __name__ == "__main__":
    main()