#!/usr/bin/env python3
"""
ct_hunt.py —— 用 crt.sh 证书透明日志找同源/关联域名

思路：同一供应商的站群常在证书里留下同组织/同注册人的其他域名。
另外直接查已知域名的证书 SAN，可能带出兄弟域名。
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

KNOWN = ["mytempl.cc", "katempl.cc", "gotempl.cc", "shotempl.pro",
         "templ.pro", "datempl.cc", "intempl.cc", "psdstencil.cc",
         "faketempl.com", "edutempl.cc", "passportclouds.com"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    allhosts = Counter()

    for d in KNOWN:
        url = f"https://crt.sh/?q=%25.{d}&output=json"
        try:
            r = s.get(url, timeout=90)
            if r.status_code != 200:
                print(f"  {d}: {r.status_code}")
                continue
            try:
                j = r.json()
            except Exception:
                print(f"  {d}: 非 JSON（可能被限流）")
                time.sleep(5); continue
            hosts = set()
            for e in j:
                for n in (e.get("name_value") or "").split("\n"):
                    n = n.strip().lower()
                    if n and "*" not in n:
                        hosts.add(n)
            for h in hosts:
                allhosts[h] += 1
            print(f"  {d}: {len(j)} 条证书, {len(hosts)} 个主机名")
        except Exception as e:
            print(f"  {d} ERR {type(e).__name__}")
        time.sleep(3)

    print("\n===== 全部主机名")
    for h, n in allhosts.most_common(60):
        print(f"  {n:>3}  {h}")
    Path("ct_hosts.json").write_text(
        json.dumps([h for h, _ in allhosts.most_common(200)], indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()