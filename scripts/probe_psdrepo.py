import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://psdrepo.com"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(BASE + "/", timeout=45)
    h = r.text
    print(f"{r.status_code} len={len(h)}")

    print("\n### 平台特征")
    for k in ["wordpress", "wp-content", "shopify", "woocommerce", "next", "__NEXT_DATA__"]:
        n = h.lower().count(k)
        if n:
            print(f"  {k}: {n}")

    print("\n### 导航/分类")
    links = sorted(set(re.findall(r'href="([^"]+)"', h)))
    cats = [l for l in links if re.search(r"categor|tag|licen|passport|id-card|document|search", l, re.I)]
    for c in cats[:25]:
        print("   ", c[:110])

    print("\n### 搜索接口")
    for u in ["/search?q=passport", "/?s=passport", "/search/passport"]:
        try:
            rr = s.get(BASE + u, timeout=40)
            print(f"  {u} -> {rr.status_code} len={len(rr.text)}")
        except Exception as e:
            print(f"  {u} -> ERR {type(e).__name__}")

    print("\n### 可能的 API")
    for u in ["/api/search?q=passport", "/api/posts?search=passport",
              "/wp-json/wp/v2/posts?search=passport&per_page=3"]:
        try:
            rr = s.get(BASE + u, timeout=40)
            if rr.status_code == 200:
                print(f"  ★ {u} -> 200 len={len(rr.text)}")
                print("     ", rr.text[:180].replace("\n", " "))
            else:
                print(f"  {u} -> {rr.status_code}")
        except Exception as e:
            print(f"  {u} -> ERR {type(e).__name__}")


if __name__ == "__main__":
    main()