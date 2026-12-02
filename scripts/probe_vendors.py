#!/usr/bin/env python3
"""
probe_vendors.py —— 探测新发现的独立供应商站点

对每个站点识别：平台 / 产品总数 / 免费池 / 下载门禁类型
"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

VENDORS = [
    "passport-psd.com", "idket.net", "docsstock.com", "roposh.com",
    "pixentry.com", "freestatements.net", "quickedit.is",
    "documentsstudio.com", "psdhd.com", "idprolab.com",
    "driverlicensetemplate.com", "documentpsd.com", "templatedownloads.net",
]


def slow(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=40)
            if r.status_code in (429, 520, 522, 503):
                time.sleep(8); continue
            return r
        except Exception:
            time.sleep(3)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}
    for h in VENDORS:
        base = f"https://{h}"
        print(f"\n=== {h}")
        r = slow(s, base + "/")
        if not r:
            print("  不可达"); out[h] = {"status": "down"}; continue
        html = r.text
        title = ""
        m = re.search(r"<title>(.*?)</title>", html, re.S)
        if m:
            title = re.sub(r"\s+", " ", m.group(1)).strip()[:60]
        plat = []
        for k, v in {"WooCommerce": "woocommerce", "OpenCart": "route=product",
                     "RiPro": "ripro-v5", "Shopify": "cdn.shopify",
                     "Wix": "wix.com", "Blogger": "blogspot"}.items():
            if v.lower() in html.lower():
                plat.append(k)
        print(f"  {r.status_code} len={len(html)} | {title}")
        print(f"  平台: {','.join(plat) or '?'}")

        total = None
        rr = slow(s, f"{base}/wp-json/wc/store/products?per_page=1")
        if rr and rr.status_code == 200:
            total = rr.headers.get("x-wp-total")

        # 免费下载参数探测
        gate = None
        free_ids = []
        for path in ["/?product_cat=free", "/free/", "/?s=free"]:
            rr = slow(s, base + path)
            if rr and rr.status_code == 200:
                free_ids = sorted(set(re.findall(r"download_free_product=(\d+)", rr.text)))
                if free_ids:
                    break
        if free_ids:
            rr = slow(s, f"{base}/?download_free_product={free_ids[0]}")
            if rr:
                if rr.status_code == 302:
                    gate = "OPEN"
                elif "turnstile" in rr.text.lower():
                    gate = "TURNSTILE"
                elif "recaptcha" in rr.text.lower():
                    gate = "RECAPTCHA"
                else:
                    gate = f"other/{rr.status_code}"
        print(f"  总产品={total} 免费样本={len(free_ids)} 门禁={gate}")
        out[h] = {"status": r.status_code, "title": title, "platform": plat,
                  "total": total, "free": len(free_ids), "gate": gate}
        time.sleep(2)

    print("\n===== 汇总")
    for k, v in out.items():
        if v.get("status") == "down":
            print(f"{k:26s} DOWN"); continue
        print(f"{k:26s} total={str(v['total']):>6} free={v['free']:>4} gate={v['gate']:12s} {','.join(v['platform'])}")
    json.dump(out, open("vendor_probe.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()