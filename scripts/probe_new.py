#!/usr/bin/env python3
"""probe_new.py —— 探测新发现的姊妹站：平台/规模/免费池"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

NEW = ["https://intempl.cc", "https://gotempl.cc", "https://www.templ.pro",
       "https://www.templ.cc", "https://passport-cloud.net",
       "https://edutempl.com", "https://mytempl.com", "https://idtempl.cc"]


def slow(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=45)
            if r.status_code in (429, 520, 522):
                time.sleep(8); continue
            return r
        except Exception:
            time.sleep(4)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}
    for base in NEW:
        print(f"\n{'=' * 60}\n{base}")
        r = slow(s, base + "/")
        if not r:
            print("  不可达"); continue
        h = r.text
        m = re.search(r"<title>(.*?)</title>", h, re.S)
        title = (m.group(1).strip() if m else "")[:60]
        plat = []
        for k, v in {"WooCommerce": "woocommerce", "OpenCart": "route=product",
                     "RiPro": "ripro-v5", "AList": "AList"}.items():
            if v.lower() in h.lower():
                plat.append(k)
        print(f"  {r.status_code} len={len(h)} {title}")
        print(f"  平台: {','.join(plat) or '?'}")

        # 免费分类探测
        free = 0
        for path in ["/?product_cat=free", "/product-category/free/"]:
            rr = slow(s, base + path)
            if rr and rr.status_code == 200:
                ids = set(re.findall(r"download_free_product=(\d+)", rr.text))
                prod = set(re.findall(r"post-(\d{4,6})", rr.text))
                if ids:
                    free = len(ids)
                    print(f"  {path}: 本页 {len(ids)} 个 download 链接")
                    break

        # REST 产品总数
        total = None
        rr = slow(s, base + "/wp-json/wc/store/products?per_page=1")
        if rr and rr.status_code == 200:
            total = rr.headers.get("x-wp-total")
            print(f"  Store API 产品总数: {total}")

        out[base] = {"status": r.status_code, "title": title,
                     "platform": plat, "free_sample": free, "total": total}
        time.sleep(2)

    print("\n===== 汇总")
    for k, v in out.items():
        print(f"{k:32s} {v['platform'] or '?':22s} 总产品={v['total']} 免费样本={v['free_sample']}")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()