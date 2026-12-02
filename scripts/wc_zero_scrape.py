#!/usr/bin/env python3
"""
wc_zero_scrape.py —— 通用 $0 产品采集器（适用于任何无 anti-bot 的 WooCommerce 站）

用法:
  python wc_zero_scrape.py --base https://roposh.com --tag roposh --limit 0
  python wc_zero_scrape.py --base https://idket.net  --tag idket

流程（每个产品）:
  cart → add-item（变体则用变体 id）→ checkout（不带 payment_method）
  → order-received 抓 download_file → 下载
"""
import argparse
import json
import random
import re
import shutil
import string
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def fetch(s, url, tries=3, **kw):
    for i in range(tries):
        try:
            return s.get(url, timeout=80, **kw)
        except Exception:
            time.sleep(4 + i * 3)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()

    base = a.base.rstrip("/")
    outdir = Path(f"./zero_{a.tag}")
    links_f = Path(f"zero_{a.tag}_links.json")
    outdir.mkdir(exist_ok=True)

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    # 1. 枚举全部 $0 产品
    print(f"[1] 枚举 {base} 的 $0 产品")
    zero = []
    page = 1
    while page <= 60:
        r = fetch(s, f"{base}/wp-json/wc/store/products?per_page=100&page={page}"
                     f"&orderby=price&order=asc")
        if not r or r.status_code != 200:
            break
        try:
            items = r.json()
        except Exception:
            break
        if not items:
            break
        z = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
        zero += z
        print(f"  p{page}: +{len(z)} 累计 {len(zero)}", flush=True)
        if not z:
            break
        page += 1
        time.sleep(1.2)

    print(f"  $0 产品 {len(zero)} 个")
    Path(f"zero_{a.tag}.json").write_text(json.dumps(
        [{"id": x["id"], "name": x["name"], "slug": x["slug"], "type": x["type"],
          "vids": [v["id"] for v in (x.get("variations") or [])]} for x in zero],
        ensure_ascii=False, indent=1), encoding="utf-8")
    if a.limit:
        zero = zero[:a.limit]

    # 2. 逐产品下单
    print(f"\n[2] 采购 {len(zero)} 个")
    done = {}
    email = None
    ok = fail = 0
    for i, x in enumerate(zero, 1):
        if email is None or i % 12 == 1:
            try: s.close()
            except Exception: pass
            s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
            email = f"zz{rand(10)}@mailinator.com"
            fetch(s, f"{base}/my-account/")
            s.post(f"{base}/my-account/", data={
                "email": email, "password": "Str0ng!x" + rand(6),
                "_wp_http_referer": "/my-account/", "register": "Register"},
                timeout=50, headers={"Referer": f"{base}/my-account/"})

        vids = x.get("vids") or [x["id"]]
        link = None
        for vid in vids:
            r = fetch(s, f"{base}/wp-json/wc/store/cart")
            if not r:
                continue
            hdr = {"Content-Type": "application/json",
                   "Nonce": r.headers.get("Nonce") or "",
                   "Cart-Token": r.headers.get("Cart-Token") or "",
                   "Origin": base, "Referer": f"{base}/"}
            r = s.post(f"{base}/wp-json/wc/store/cart/add-item",
                       json={"id": vid, "quantity": 1}, headers=hdr, timeout=50)
            if r.status_code not in (200, 201):
                continue
            hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
            hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]
            r = s.post(f"{base}/wp-json/wc/store/checkout", json={
                "billing_address": {"first_name": "T", "last_name": "U",
                                    "address_1": "1 St", "city": "C", "state": "",
                                    "postcode": "00000", "country": "US",
                                    "email": email, "phone": "000"},
                "shipping_address": {"first_name": "T", "last_name": "U",
                                     "address_1": "1 St", "city": "C", "state": "",
                                     "postcode": "00000", "country": "US"}},
                headers=hdr, timeout=70)
            if r.status_code not in (200, 201):
                continue
            try:
                j = r.json()
            except Exception:
                continue
            # 优先用 payment_result.redirect_url（各站路径不同）
            cand = []
            pr = (j.get("payment_result") or {}).get("redirect_url") or ""
            if pr:
                cand.append(pr)
            cand += [f"{base}/checkout/order-received/{j['order_id']}/?key={j.get('order_key')}",
                     f"{base}/checkoutpage/order-received/{j['order_id']}/?key={j.get('order_key')}"]
            for rr_url in cand:
                rr = fetch(s, rr_url)
                if not rr or rr.status_code != 200:
                    continue
                m = re.search(r'href="([^"]*download_file=\d+[^"]*)"', rr.text)
                if not m:
                    m = re.search(r'(https?://[^\s"\'<>]*download_file=\d+[^\s"\'<>]*)', rr.text)
                if m:
                    link = m.group(1).replace("&#038;", "&").replace("&amp;", "&")
                    break

        done[str(x["id"])] = {"name": x["name"], "link": link or ""}
        if link:
            ok += 1
        else:
            fail += 1
        if i % 5 == 0 or i == len(zero):
            links_f.write_text(json.dumps(done, ensure_ascii=False, indent=1),
                               encoding="utf-8")
            print(f"  {i}/{len(zero)} 链接 {ok}", flush=True)
        time.sleep(1.2)

    links_f.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n完成：{ok} 拿到链接，{fail} 失败")


if __name__ == "__main__":
    main()