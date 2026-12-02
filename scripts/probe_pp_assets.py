import json
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://passportpsds.com"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("### 站点结构探查")
    for p in ["/assets/js/global.js", "/assets/js/front_custom.js",
              "/sitemap.xml", "/robots.txt", "/assets/"]:
        try:
            r = s.get(BASE + p, timeout=45)
            print(f"  {p:34s} {r.status_code} len={len(r.text)}")
            if r.status_code == 200 and p.endswith(".js"):
                t = r.text
                for kw in ["ajax", "api", "product", "price", "download", "cart"]:
                    n = len(re.findall(kw, t, re.I))
                    if n:
                        print(f"      '{kw}' -> {n}")
                for u in sorted(set(re.findall(r"""['"](/[a-z0-9/_.-]+\.(?:json|php))['"]""", t)))[:8]:
                    print("      path:", u)
        except Exception as e:
            print(f"  {p:34s} ERR {type(e).__name__}")

    print("\n### sitemap 里的产品页")
    r = s.get(BASE + "/sitemap.xml", timeout=45)
    if r.status_code == 200:
        locs = re.findall(r"<loc>(.*?)</loc>", r.text)
        print(f"  {len(locs)} 个 URL")
        prods = [x for x in locs if "/product/" in x]
        print(f"  产品页 {len(prods)}")
        for x in prods[:10]:
            print("   ", x[:100])

    print("\n### 试常见 API 路径")
    for p in ["/api/products.json", "/assets/data/products.json",
              "/data/products.json", "/products.json",
              "/assets/js/products.js"]:
        try:
            r = s.get(BASE + p, timeout=30)
            if r.status_code == 200 and len(r.text) > 50:
                print(f"  ★ {p} -> 200 len={len(r.text)}")
                print("     ", r.text[:160].replace("\n", " "))
        except Exception:
            pass


if __name__ == "__main__":
    main()