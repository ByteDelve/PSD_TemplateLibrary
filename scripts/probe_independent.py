import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://mehran-system.ir", "https://www.paulotravels.com"]
KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|visa|ssn", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    for base in SITES:
        print(f"\n{'=' * 62}\n{base}")
        try:
            r = s.get(base + "/", timeout=50)
        except Exception as e:
            print("  不可达", type(e).__name__); continue
        m = re.search(r"<title>(.*?)</title>", r.text, re.S)
        print(f"  {r.status_code} len={len(r.text)} | {(m.group(1).strip() if m else '')[:60]}")

        for k in ["woocommerce", "wp-content", "shopify", "opencart",
                  "bigcommerce", "static"]:
            n = r.text.lower().count(k)
            if n:
                print(f"  {k}: {n}")

        r2 = s.get(f"{base}/wp-json/wc/store/products?per_page=1", timeout=50)
        print(f"  wc/store: {r2.status_code} total={r2.headers.get('x-wp-total')}")

        if r2.status_code == 200:
            r3 = s.get(f"{base}/wp-json/wc/store/products?per_page=100"
                       f"&orderby=price&order=asc", timeout=60)
            if r3.status_code == 200:
                items = r3.json()
                zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
                zk = [x for x in zero if KYC.search(x["name"])]
                pur = [x for x in zk if x.get("is_purchasable", True)
                       and x.get("type") != "external"]
                print(f"  $0={len(zero)} $0KYC={len(zk)} 可购={len(pur)}")
                for x in pur[:8]:
                    print(f"     · {x['name'][:58]}")
                # 媒体库
                r4 = s.get(f"{base}/wp-json/wp/v2/media?search=zip&per_page=100",
                           timeout=60)
                if r4.status_code == 200:
                    try:
                        mm = r4.json()
                        zips = [x["source_url"] for x in mm
                                if re.search(r"\.(zip|psd)$",
                                             x.get("source_url", ""), re.I)]
                        print(f"  媒体库 zip: {len(zips)}")
                        for z in zips[:5]:
                            print("     ★", z[:100])
                    except Exception:
                        pass
        time.sleep(2)


if __name__ == "__main__":
    main()