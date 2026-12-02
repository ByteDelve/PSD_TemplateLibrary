#!/usr/bin/env python3
"""
harvest_free_cert.py —— 遍历去重后的免费证件类，逐个站试下载

对每个唯一产品，找持有它的所有站点，逐个试 `?download_free_product=`，
命中的立刻下载。
"""
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./free_cert")


def main():
    items = json.loads(Path("free_dedup.json").read_text(encoding="utf-8"))
    cert = [x for x in items if x["cat"] in ("证件", "学历", "账单")]
    print(f"免费证件/学历/账单（去重）{len(cert)} 个")

    OUT.mkdir(exist_ok=True)
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    ok = fail = 0
    log = []

    for x in cert:
        got = None
        for st in x["stores"]:
            base = f"https://{st['store']}"
            pid = st["id"]
            try:
                r = s.get(f"{base}/?download_free_product={pid}",
                          timeout=60, allow_redirects=False)
                loc = r.headers.get("location") or ""
            except Exception:
                continue
            if not loc:
                continue
            # 下载
            try:
                rr = s.get(loc, timeout=900, allow_redirects=True)
                if rr.status_code != 200 or len(rr.content) < 2000:
                    continue
                safe = re.sub(r"[^\w.\-]+", "_", x["name"])[:90]
                npsd = 0
                if rr.content[:2] == b"PK":
                    tmp = OUT / (safe + ".zip")
                    tmp.write_bytes(rr.content)
                    try:
                        with zipfile.ZipFile(tmp) as z:
                            psds = [m for m in z.namelist() if m.lower().endswith(".psd")]
                            npsd = len(psds)
                            for m in psds:
                                try:
                                    z.extract(m, OUT / safe)
                                except Exception:
                                    pass
                        tmp.unlink()
                        if not npsd:
                            import shutil
                            shutil.rmtree(OUT / safe, ignore_errors=True)
                    except Exception:
                        pass
                else:
                    (OUT / (safe + ".bin")).write_bytes(rr.content)
                    npsd = 1
                got = (st["store"], len(rr.content), npsd)
                break
            except Exception:
                continue

        if got:
            ok += 1
            print(f"  ✓ [{got[0]:20s}] {got[1]//1024:>6}KB PSD={got[2]} {x['name'][:46]}")
        else:
            fail += 1
            print(f"  ✗ {x['name'][:56]}")
        log.append({"name": x["name"], "cat": x["cat"], "got": got})
        time.sleep(1.2)

    json.dump(log, open("free_cert_log.json", "w"), ensure_ascii=False, indent=1)
    print(f"\n完成 ok={ok} fail={fail} -> {OUT}")


if __name__ == "__main__":
    main()