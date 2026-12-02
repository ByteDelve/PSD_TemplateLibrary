#!/usr/bin/env python3
"""
mr_links.py —— 阶段一：只为每个 $0 产品拿到 download_file 链接（不做下载）
输出 mv_links.json，后续并行下载。

每 12 个产品换一次账号，避免同一账号订单过多触发风控。
"""
import json
import random
import re
import string
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"
LINKS = Path("mv_links.json")


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))


def fetch(s, url, tries=3, **kw):
    for i in range(tries):
        try:
            return s.get(url, timeout=60, **kw)
        except Exception:
            time.sleep(4 + i * 3)
    return None


def main():
    prods = json.loads(Path("mv_zero.json").read_text(encoding="utf-8"))
    done = json.loads(LINKS.read_text(encoding="utf-8")) if LINKS.exists() else {}
    todo = [p for p in prods if str(p["id"]) not in done]
    print(f"总 {len(prods)}，待处理 {len(todo)}")

    s = None
    email = None
    for i, p in enumerate(todo, 1):
        if s is None or i % 12 == 1:
            try: s.close()
            except Exception: pass
            s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
            email = f"mv{rand(10)}@mailinator.com"
            fetch(s, f"{BASE}/my-account/")
            s.post(f"{BASE}/my-account/",
                   data={"email": email, "password": "Str0ng!x" + rand(6),
                         "_wp_http_referer": "/my-account/", "register": "Register"},
                   timeout=50, headers={"Referer": f"{BASE}/my-account/"})

        vids = p.get("vids") or [p["id"]]
        got = None
        for vid in vids:
            r = fetch(s, f"{BASE}/wp-json/wc/store/cart")
            if not r:
                continue
            hdr = {"Content-Type": "application/json",
                   "Nonce": r.headers.get("Nonce") or "",
                   "Cart-Token": r.headers.get("Cart-Token") or "",
                   "Origin": BASE, "Referer": f"{BASE}/"}
            r = s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
                       json={"id": vid, "quantity": 1}, headers=hdr, timeout=50)
            if r.status_code not in (200, 201):
                continue
            hdr["Nonce"] = r.headers.get("Nonce") or hdr["Nonce"]
            hdr["Cart-Token"] = r.headers.get("Cart-Token") or hdr["Cart-Token"]
            body = {"billing_address": {"first_name": "T", "last_name": "U",
                                        "address_1": "1 St", "city": "C", "state": "",
                                        "postcode": "00000", "country": "US",
                                        "email": email, "phone": "000"},
                    "shipping_address": {"first_name": "T", "last_name": "U",
                                         "address_1": "1 St", "city": "C", "state": "",
                                         "postcode": "00000", "country": "US"}}
            r = s.post(f"{BASE}/wp-json/wc/store/checkout", json=body,
                       headers=hdr, timeout=60)
            if r.status_code not in (200, 201):
                continue
            j = r.json()
            rr = fetch(s, f"{BASE}/checkout/order-received/{j['order_id']}/"
                           f"?key={j.get('order_key')}")
            if not rr:
                continue
            m = re.search(r'href="([^"]*download_file=\d+[^"]*)"', rr.text)
            if m:
                got = m.group(1).replace("&#038;", "&").replace("&amp;", "&")
                break

        done[str(p["id"])] = {"name": p["name"], "link": got or ""}
        if i % 10 == 0:
            LINKS.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            n_ok = sum(1 for v in done.values() if v["link"])
            print(f"  {i}/{len(todo)}  链接 {n_ok}", flush=True)
        time.sleep(1.2)

    LINKS.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    n_ok = sum(1 for v in done.values() if v["link"])
    print(f"\n完成：{len(done)} 个产品，拿到链接 {n_ok} 个")


if __name__ == "__main__":
    main()