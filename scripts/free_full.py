#!/usr/bin/env python3
"""
free_full.py —— 2224 个免费产品：取名称 → 筛 PSD → 解析 → 下载

阶段：
  meta     : REST include 批量取名称/价格（判断哪些含 psd）
  dl       : 解析 dropbox 直链并下载，优先 psd 类
"""
import argparse
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./psd_pool3")
META = Path("free_meta.json")
RESOLVED = Path("free_resolved3.json")


def sess():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def slow(s, url, tries=6, **kw):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60, **kw)
            if r.status_code == 429:
                time.sleep(15 + i * 15); continue
            return r
        except Exception:
            time.sleep(6)
    return None


def stage_meta():
    ids = json.loads(Path("free_ids.json").read_text())
    meta = json.loads(META.read_text()) if META.exists() else {}
    s = sess()
    for base, arr in ids.items():
        arr = [x for x in arr if str(x) not in meta]
        if not arr:
            continue
        for i in range(0, len(arr), 100):
            chunk = arr[i:i + 100]
            rr = slow(s, f"{base}/wp-json/wc/store/products?"
                          f"include={','.join(map(str, chunk))}&per_page=100")
            if rr and rr.status_code == 200:
                for x in rr.json():
                    meta[str(x["id"])] = {
                        "site": base, "name": x["name"], "slug": x["slug"],
                        "price": x["prices"]["price"],
                    }
            print(f"  {base} {i + len(chunk)}/{len(arr)} 累计 {len(meta)}")
            time.sleep(1)
        META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")

    psd = [k for k, v in meta.items() if re.search(r"\bPSD|Photoshop", v["name"], re.I)]
    print(f"\n总计 {len(meta)} 个免费产品，名称含 PSD/Photoshop 的 {len(psd)} 个")


def stage_dl(only_psd: bool):
    meta = json.loads(META.read_text())
    done = json.loads(RESOLVED.read_text()) if RESOLVED.exists() else {}
    s = sess()

    todo = {k: v for k, v in meta.items() if k not in done}
    if only_psd:
        todo = {k: v for k, v in todo.items()
                if re.search(r"\bPSD|Photoshop", v["name"], re.I)}
    print(f"待处理 {len(todo)} / {len(meta)}")

    OUT.mkdir(exist_ok=True)
    ok = fail = 0
    for n, (pid, info) in enumerate(todo.items(), 1):
        url = f"{info['site']}?download_free_product={pid}"
        r = slow(s, url, allow_redirects=False)
        loc = (r.headers.get("location") or "") if r else ""
        done[pid] = dict(info, url=loc)
        if not loc:
            fail += 1
            if n % 50 == 0:
                print(f"  {n} 解析中，OK {ok} 无链接 {fail}")
            RESOLVED.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(3)
            continue

        m = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
        fname = m.group(1) if m else f"{pid}.zip"
        safe = re.sub(r"[^\w.\-]+", "_", f"{pid}_{fname}")[:120]
        dest = OUT / safe
        if dest.exists() and dest.stat().st_size > 2000:
            ok += 1
            continue
        try:
            rr = s.get(loc, timeout=300, allow_redirects=True)
            if rr.status_code >= 400 or len(rr.content) < 2000:
                raise RuntimeError("bad payload")
            dest.write_bytes(rr.content)
            note = ""
            if safe.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(dest) as z:
                        psd = [x for x in z.namelist() if x.lower().endswith(".psd")]
                        z.extractall(OUT / dest.stem)
                        if psd:
                            note = f" ★{len(psd)}PSD {psd[0][:40]}"
                except Exception:
                    pass
            ok += 1
            print(f"  {n:>5} OK {len(rr.content)//1024:>7}KB {safe[:50]}{note}")
        except Exception as e:
            fail += 1
            if n % 20 == 0:
                print(f"  {n:>5} FAIL {type(e).__name__} {safe[:45]}")
        RESOLVED.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(3)

    print(f"\n完成 ok={ok} fail={fail}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["meta", "dl"])
    ap.add_argument("--psd-only", action="store_true")
    a = ap.parse_args()
    stage_meta() if a.stage == "meta" else stage_dl(a.psd_only)


if __name__ == "__main__":
    main()