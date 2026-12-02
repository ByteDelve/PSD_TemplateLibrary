import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

BASE = "https://passportpsds.com"
KYC = re.compile(r"passport|licen[cs]e|driv|identity|id card|visa|ssn", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    r = s.get(BASE + "/", timeout=45)
    m = re.search(r"<title>(.*?)</title>", r.text, re.S)
    print(f"{r.status_code} len={len(r.text)} | {(m.group(1).strip() if m else '')[:70]}")

    for k in ["woocommerce", "wp-content", "shopify", "opencart", "static"]:
        n = r.text.lower().count(k)
        if n:
            print(f"  {k}: {n}")

    print("\n### Store API")
    r2 = s.get(f"{BASE}/wp-json/wc/store/products?per_page=1", timeout=45)
    print("  wc/store:", r2.status_code, "total:", r2.headers.get("x-wp-total"))

    print("\n### 分类页")
    r3 = s.get(f"{BASE}/category/psd-templates/index.html", timeout=50)
    print("  cat:", r3.status_code, len(r3.text))
    links = sorted(set(re.findall(r'href="([^"]+)"', r3.text)))
    items = [l for l in links if re.search(r"\.html$", l) and "category" not in l]
    print(f"  条目 {len(items)}")
    for i in items[:12]:
        print("   ", i[:100])

    print("\n### 详情页结构")
    if items:
        u = items[0] if items[0].startswith("http") else BASE + "/category/psd-templates/" + items[0].lstrip("./")
        r4 = s.get(u, timeout=50)
        print(f"  {u[-60:]}: {r4.status_code} len={len(r4.text)}")
        zips = re.findall(r'href="([^"]*\.(?:zip|psd|rar))"', r4.text, re.I)
        print("  文件链接:", zips[:5])
        for kw in ["download", "dropbox", "baidu", "lanzou", "mega", "mediafire"]:
            n = len(re.findall(kw, r4.text, re.I))
            if n:
                print(f"  '{kw}' -> {n}")


if __name__ == "__main__":
    main()