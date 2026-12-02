#!/usr/bin/env python3
"""
enum_new.py —— 枚举 gotempl / templ.pro / intempl 的 free 分类 + 取名 + 筛 PSD
用法: python enum_new.py <base> <outprefix>
"""
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def slow(s, url, tries=6):
    for i in range(tries):
        try:
            r = s.get(url, timeout=55)
            if r.status_code in (429, 520, 522, 503):
                time.sleep(12 + i * 8); continue
            return r
        except Exception:
            time.sleep(5)
    return None


def main():
    base = sys.argv[1]
    pre = sys.argv[2]
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    ids = set()
    page = 1
    while page <= 400:
        url = f"{base}/?product_cat=free" + ("" if page == 1 else f"&paged={page}")
        r = slow(s, url)
        if not r or r.status_code != 200:
            print(f"p{page} -> {getattr(r,'status_code','ERR')}"); break
        found = set(re.findall(r"download_free_product=(\d+)", r.text))
        if not found:
            print(f"p{page} 空，停止"); break
        before = len(ids)
        ids |= found
        if page % 20 == 0 or page <= 2:
            print(f"  p{page} +{len(ids)-before} 累计 {len(ids)}", flush=True)
        if len(ids) == before and page > 2:
            print(f"p{page} 无新增，停止"); break
        page += 1
        time.sleep(1.0)

    print(f"\n★ {base} 免费项 {len(ids)}")
    Path(f"{pre}_free.json").write_text(json.dumps(sorted(ids)), encoding="utf-8")

    # 取名
    meta = {}
    lst = sorted(ids)
    for i in range(0, len(lst), 100):
        chunk = lst[i:i + 100]
        r = slow(s, f"{base}/wp-json/wc/store/products?"
                     f"include={','.join(map(str, chunk))}&per_page=100")
        if r and r.status_code == 200:
            for x in r.json():
                meta[str(x["id"])] = {"name": x["name"], "slug": x["slug"],
                                      "price": x["prices"]["price"]}
        print(f"  meta {i + len(chunk)}/{len(lst)}", flush=True)
        time.sleep(1.2)

    Path(f"{pre}_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

    kw = r"passport|licence|license|driving|identity card|id card|national id|visa|residence permit|birth certificate|diploma|bank statement|utility bill"
    kyc = [k for k, v in meta.items()
           if re.search(kw, v["name"], re.I)
           and not re.search(r"cat |dog |animal|pet |badge|banner|\d+x\d+", v["name"], re.I)]
    Path(f"{pre}_kyc.json").write_text(json.dumps(kyc), encoding="utf-8")
    print(f"\n★ 拿到详情 {len(meta)}，证件类 {len(kyc)}")


if __name__ == "__main__":
    main()