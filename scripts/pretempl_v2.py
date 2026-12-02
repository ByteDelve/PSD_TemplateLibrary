import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://pretempl.cc"
OUT = Path("./pretempl_pool")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)

    # 用 Store API 找 $0 的护照/证件类
    ids = []
    for kw in ["passport", "licen", "driv", "visa", "id card", "identity"]:
        page = 1
        while page <= 20:
            r = s.get(f"{BASE}/wp-json/wc/store/products?search={kw}"
                      f"&per_page=100&page={page}", timeout=60)
            if r.status_code != 200:
                break
            try:
                items = r.json()
            except Exception:
                break
            if not items:
                break
            zero = [x for x in items if x["prices"]["price"] in ("0", "0.00", 0)]
            for x in zero:
                ids.append({"id": x["id"], "name": x["name"], "type": x["type"],
                            "vids": [v["id"] for v in (x.get("variations") or [])],
                            "purchasable": x.get("is_purchasable")})
            if len(items) < 100:
                break
            page += 1
            time.sleep(0.6)
        print(f"  search={kw}: 累计 $0 {len(ids)}")

    # 去重
    seen = set()
    uniq = []
    for x in ids:
        if x["id"] in seen:
            continue
        seen.add(x["id"])
        uniq.append(x)
    print(f"\n$0 证件类 {len(uniq)} 个")
    for x in uniq[:15]:
        print(f"  {x['id']:>7} purchasable={x['purchasable']} {x['name'][:56]}")

    Path("pretempl_zero.json").write_text(
        json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")

    # 测下载
    got = psd_n = 0
    for x in uniq:
        if not x["purchasable"]:
            continue
        pid = (x["vids"] or [x["id"]])[0]
        r = s.get(f"{BASE}/?download_free_product={pid}", timeout=45,
                  allow_redirects=False)
        loc = r.headers.get("location") or ""
        if not loc:
            print(f"  ✗ {x['name'][:44]} -> {r.status_code}")
            continue
        name = re.sub(r"[^\w.\-]+", "_", loc.split("/")[-1].split("?")[0])[:100]
        dest = OUT / name
        if dest.exists():
            got += 1
            continue
        try:
            rr = s.get(loc, timeout=600, allow_redirects=True)
            if rr.status_code != 200 or len(rr.content) < 500:
                continue
            dest.write_bytes(rr.content)
            got += 1
            cnt = 0
            if name.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(dest) as z:
                        psds = [m for m in z.namelist() if m.lower().endswith(".psd")]
                        cnt = len(psds)
                        for m in psds[:10]:
                            try:
                                z.extract(m, OUT / dest.stem)
                            except Exception:
                                pass
                except Exception:
                    pass
            psd_n += cnt
            print(f"  ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:50]}")
        except Exception as e:
            print(f"  ✗ {name[:40]} {type(e).__name__}")
        time.sleep(0.4)
    print(f"\n完成 下载={got} PSD={psd_n}")


if __name__ == "__main__":
    main()