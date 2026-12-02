#!/usr/bin/env python3
"""
other_paths.py —— 检查其他可能的文件暴露路径

WooCommerce / WordPress 生态里，除了 media 和 woocommerce_uploads，
文件还可能落在：
  · /wp-content/uploads/YYYY/MM/   （媒体库，已验证）
  · /wp-content/uploads/sites/N/
  · /downloads/  /files/  /files-download/
  · /wp-content/uploads/woocommerce_uploads/  （受保护）
  · /wp-content/uploads/edd/       （Easy Digital Downloads）
  · /wp-content/uploads/wc-logs/
  · /wp-content/uploads/product-images/

另外测：
  · EDD 的 ?edd_action=get_manifest&product_id=
  · WC 的 /?wc-api=wc_download_api
"""
import json
import re
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["https://mr-verify.net", "https://roposh.com", "https://datempl.cc",
         "https://mytempl.cc", "https://allpsdtemplates.com", "https://katempl.cc"]

PATHS = [
    "/downloads/", "/files/", "/files-download/", "/download/",
    "/wp-content/uploads/edd/", "/wp-content/uploads/wc-logs/",
    "/wp-content/uploads/sites/", "/wp-content/uploads/product-images/",
    "/wp-content/uploads/2023/", "/wp-content/uploads/2022/",
    "/wp-content/uploads/2021/", "/wp-content/uploads/2020/",
    "/wp-content/uploads/woocommerce_uploads/.htaccess",
    "/wp-content/uploads/woocommerce_uploads/index.html",
]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    report = {}
    for base in SITES:
        host = base.split("//")[1]
        print(f"\n=== {host}")
        rec = {}
        for p in PATHS:
            try:
                r = s.get(base + p, timeout=30, allow_redirects=False)
                if r.status_code == 200 and (len(r.text or "") > 100 or len(r.content) > 500):
                    body = (r.text or "")[:120].replace("\n", " ")
                    print(f"  ★ {p:48s} 200 {len(r.content)}B {body[:60]}")
                    rec[p] = {"status": 200, "size": len(r.content)}
                elif r.status_code not in (403, 404, 301, 302):
                    print(f"    {p:48s} {r.status_code}")
            except Exception:
                pass
            time.sleep(0.3)
        report[host] = rec
    json.dump(report, open("other_paths.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()