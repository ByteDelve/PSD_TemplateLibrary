#!/usr/bin/env python3
"""wc_order.py —— 读订单详情，提取 downloadable 下载地址"""
import json
import re
import sys
import time

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://mr-verify.net"
ORDER_ID = "203260"
ORDER_KEY = "wc_order_O8iVyWKkGsFmu"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    # 先重建 cart token（同一 cookie jar 里应已存在）
    r = s.get(f"{BASE}/wp-json/wc/store/cart", timeout=45)
    tok = r.headers.get("Cart-Token") or ""
    nonce = r.headers.get("Nonce") or ""
    print("cart", r.status_code, "token?", bool(tok))

    for q in [f"?key={ORDER_KEY}", f"?order_key={ORDER_KEY}", ""]:
        u = f"{BASE}/wp-json/wc/store/order/{ORDER_ID}{q}"
        try:
            rr = s.get(u, timeout=45, headers={"Cart-Token": tok, "Nonce": nonce})
            print(f"\n{u[-60:]} -> {rr.status_code} len={len(rr.text)}")
            print("  ", rr.text[:400])
            if rr.status_code == 200:
                j = rr.json()
                print("  keys:", list(j.keys()))
                # 找 download 字段
                txt = json.dumps(j)
                for pat in ["download", "\.zip", "\.psd"]:
                    n = len(re.findall(pat, txt, re.I))
                    if n:
                        print(f"  '{pat}' 命中 {n}")
                return
        except Exception as e:
            print("  ERR", type(e).__name__)
        time.sleep(1)


if __name__ == "__main__":
    main()