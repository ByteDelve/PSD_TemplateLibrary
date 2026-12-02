#!/usr/bin/env python3
"""
wayback_hunt.py —— 在 Wayback Machine 里找这些站点的历史快照，
抽取所有 download_free_product 链接（旧快照里可能含现已付费的产品）
"""
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")

SITES = ["mytempl.cc", "katempl.cc", "gotempl.cc", "shotempl.pro",
         "templ.pro", "datempl.cc", "intempl.cc", "psdstencil.cc",
         "faketempl.com", "passportclouds.com"]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    out = {}

    for d in SITES:
        print(f"\n=== {d}")
        # CDX API：列出所有归档 URL
        url = (f"http://web.archive.org/cdx/search/cdx?url={d}/*"
               f"&output=json&fl=original,timestamp,statuscode&collapse=urlkey&limit=3000")
        try:
            r = s.get(url, timeout=120)
            if r.status_code != 200:
                print(f"  CDX {r.status_code}"); time.sleep(3); continue
            try:
                rows = r.json()
            except Exception:
                print("  非 JSON"); time.sleep(3); continue
            if len(rows) < 2:
                print(f"  {len(rows)} 行"); continue
            header, data = rows[0], rows[1:]
            print(f"  归档 URL {len(data)} 条")
            ids = set()
            for row in data:
                u = row[0]
                m = re.search(r"download_free_product=(\d+)", u)
                if m:
                    ids.add(m.group(1))
            print(f"  含 download_free_product 的 id: {len(ids)} 个")
            out[d] = {"archived": len(data), "ids": sorted(ids)[:2000]}
        except Exception as e:
            print(f"  ERR {type(e).__name__} {str(e)[:60]}")
        time.sleep(4)

    Path("wayback_ids.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n===== 汇总")
    for k, v in out.items():
        print(f"{k:24s} 归档 {v['archived']:>5}  free_ids {len(v['ids'])}")


if __name__ == "__main__":
    main()