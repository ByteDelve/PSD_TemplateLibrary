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
KYC = re.compile(r"passport|licen|driv|visa|id card|identity|ssn|diploma|birth", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)

    # 枚举 passport-psd 分类
    ids = set()
    for path in ["/product-category/passport-psd/",
                 "/product-category/id-card-psd/",
                 "/product-category/driving-license-psd/",
                 "/product-category/free/"]:
        page = 1
        while page <= 30:
            u = BASE + path + ("" if page == 1 else f"page/{page}/")
            try:
                r = s.get(u, timeout=45)
            except Exception:
                break
            if r.status_code != 200:
                break
            found = set(re.findall(r"download_free_product=(\d+)", r.text))
            ids |= found
            if not found:
                break
            page += 1
            time.sleep(0.8)
        print(f"  {path}: 累计 {len(ids)}")

    print(f"\n模板 id {len(ids)} 个")

    # 逐个测下载门禁
    open_ids = []
    for pid in sorted(ids):
        r = s.get(f"{BASE}/?download_free_product={pid}", timeout=40,
                  allow_redirects=False)
        if r.status_code == 302:
            loc = r.headers.get("location") or ""
            open_ids.append((pid, loc))
            print(f"  ★ {pid} OPEN {loc[:70]}")
        time.sleep(0.4)

    print(f"\nOPEN {len(open_ids)} 个")
    psd_n = 0
    for pid, loc in open_ids:
        name = re.sub(r"[^\w.\-]+", "_", loc.split("/")[-1].split("?")[0])[:100]
        dest = OUT / name
        if dest.exists():
            continue
        try:
            rr = s.get(loc, timeout=600, allow_redirects=True)
            if rr.status_code != 200 or len(rr.content) < 500:
                continue
            dest.write_bytes(rr.content)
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
            print(f"  ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:52]}")
        except Exception as e:
            print(f"  ✗ {name[:40]} {type(e).__name__}")
        time.sleep(0.4)
    print(f"\n解出 PSD {psd_n}")


if __name__ == "__main__":
    main()