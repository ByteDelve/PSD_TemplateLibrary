import json
import re
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://oxtempl.cc", "https://editable-templates.cc", "https://pretempl.cc"]
KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|national id|visa|"
                 r"residence|birth|diploma|ssn|bank|statement|bill", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for base in SITES:
        print(f"\n{'=' * 62}\n{base}")
        try:
            r = s.get(base + "/", timeout=45)
        except Exception as e:
            print("  不可达", type(e).__name__); continue
        m = re.search(r"<title>(.*?)</title>", r.text, re.S)
        print(f"  {r.status_code} {(re.sub(chr(10),' ',m.group(1)).strip() if m else '')[:56]}")

        r2 = s.get(f"{base}/wp-json/wc/store/products?per_page=60"
                   f"&orderby=price&order=asc", timeout=55)
        if r2.status_code != 200:
            print("  非 WC:", r2.status_code); continue
        items = r2.json()
        total = r2.headers.get("x-wp-total")
        zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
        zkyc = [x for x in zero if KYC.search(x["name"])]
        purch = [x for x in zkyc if x.get("is_purchasable", True)
                 and x.get("type") != "external"]
        print(f"  总={total} $0={len(zero)} $0KYC={len(zkyc)} 可购={len(purch)}")
        for x in purch[:10]:
            print(f"     · {x['name'][:60]}")

        # 测 download_free_product
        if purch:
            pid = purch[0]["id"]
            rr = s.get(f"{base}/?download_free_product={pid}", timeout=50,
                       allow_redirects=False)
            loc = rr.headers.get("location") or ""
            state = ("OPEN " + loc[:50]) if loc else (
                "TURNSTILE" if "turnstile" in (rr.text or "").lower()
                else f"OTHER/{rr.status_code}")
            print(f"  门禁: {state}")

        json.dump({"base": base, "ids": [x["id"] for x in purch]},
                  open(f"zero_{base.split('//')[1].split('.')[0]}.json", "w"), indent=1)
        time.sleep(2)


if __name__ == "__main__":
    main()