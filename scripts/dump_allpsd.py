import json
import re
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLDBTRU9Q2LQ5IIV7NK21P"
         if False else "socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://allpsdtemplates.com"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    allp = []
    page = 1
    while page <= 8:
        r = s.get(f"{BASE}/wp-json/wc/store/products?per_page=100&page={page}",
                  timeout=60)
        if r.status_code != 200:
            print("page", page, r.status_code); break
        items = r.json()
        if not items:
            break
        allp += [{"id": x["id"], "name": x["name"], "price": x["prices"]["price"],
                  "type": x["type"], "slug": x["slug"],
                  "is_purchasable": x.get("is_purchasable"),
                  "permalink": x.get("permalink", "")} for x in items]
        print(f"  page {page}: +{len(items)} 累计 {len(allp)}")
        if len(items) < 100:
            break
        page += 1
        time.sleep(1)

    Path("allpsd_catalog.json").write_text(
        json.dumps(allp, ensure_ascii=False, indent=1), encoding="utf-8")

    prices = sorted({x["price"] for x in allp})
    print(f"\n产品 {len(allp)}，价格档位 {prices[:10]}")
    zero = [x for x in allp if x["price"] in ("0", "0.00")]
    print(f"$0 产品 {len(zero)}")

    # 分类统计
    def cat(n):
        n = n.lower()
        for k in ["passport", "driver license", "id card", "visa", "ssn",
                  "bank", "utility", "diploma", "birth", "marriage"]:
            if k in n:
                return k
        return "other"

    from collections import Counter
    c = Counter(cat(x["name"]) for x in allp)
    print("\n类别:")
    for k, v in c.most_common():
        print(f"  {k:16s} {v}")


if __name__ == "__main__":
    main()