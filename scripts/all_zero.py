#!/usr/bin/env python3
"""
all_zero.py —— 对全网已知域名批量查 $0 KYC 产品，命中的直接跑结账

覆盖：templ 站群 19 个 + roposh/mr-verify/idket 等独立站
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

DOMAINS = [
    # templ 站群
    "mytempl.cc", "katempl.cc", "gotempl.cc", "datempl.cc", "intempl.cc",
    "shotempl.cc", "templ.cc", "templ.pro", "faketempl.cc", "shoptempl.com",
    "extempl.cc", "doctempl.cc", "edutempl.cc",
    # 独立站
    "roposh.com", "mr-verify.net", "idket.net", "quickedit.is", "psdhd.com",
    "idprolab.com", "documentsstudio.com", "pixentry.com",
]

KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|national id|visa|"
                 r"residence|birth|diploma|ssn|bank|statement|bill", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    found = {}

    for h in DOMAINS:
        base = f"https://{h}"
        line = f"{h:24s}"
        try:
            r = s.get(f"{base}/wp-json/wc/store/products?per_page=60"
                      f"&orderby=price&order=asc", timeout=45)
        except Exception:
            print(f"{line} DOWN"); continue
        if r.status_code != 200:
            print(f"{line} 非WC({r.status_code})"); continue
        try:
            items = r.json()
        except Exception:
            print(f"{line} 非JSON"); continue

        total = r.headers.get("x-wp-total")
        zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
        zkyc = [x for x in zero if KYC.search(x["name"])]
        purchasable = [x for x in zkyc if x.get("is_purchasable", True) and x.get("type") != "external"]
        print(f"{line} 总={total:>6} $0={len(zero):>3} $0KYC={len(zkyc):>3} 可购={len(purchasable):>3}")
        if purchasable:
            found[h] = {"total": total, "n": len(purchasable),
                        "samples": [x["name"][:55] for x in purchasable[:5]],
                        "ids": [x["id"] for x in purchasable]}
            for n in found[h]["samples"]:
                print(f"      · {n}")
        time.sleep(2)

    json.dump(found, open("all_zero.json", "w"), ensure_ascii=False, indent=1)
    print(f"\n===== 有 $0 可购 KYC 产品的站：{len(found)} 个")
    for k, v in found.items():
        print(f"  {k:24s} {v['n']} 个")


if __name__ == "__main__":
    main()