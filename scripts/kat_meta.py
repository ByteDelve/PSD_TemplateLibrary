#!/usr/bin/env python3
"""
kat_meta.py —— 取 katempl 免费项名称，筛 PSD，然后下载

用法：
  python kat_meta.py meta       # 取名 + 筛 PSD
  python kat_meta.py dl         # 下载 PSD 类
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
BASE = "https://katempl.cc"
META = Path("kat_meta.json")
RES = Path("kat_resolved.json")
OUT = Path("./psd_pool4")


def sess():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def slow(s, url, tries=6, **kw):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60, **kw)
            if r.status_code in (429, 520, 522):
                time.sleep(12 + i * 12); continue
            return r
        except Exception:
            time.sleep(6)
    return None


def meta():
    ids = json.loads(Path("free_katempl_free.json").read_text())
    m = json.loads(META.read_text()) if META.exists() else {}
    todo = [i for i in ids if str(i) not in m]
    print(f"共 {len(ids)}，待取 {len(todo)}")
    s = sess()
    for i in range(0, len(todo), 100):
        chunk = todo[i:i + 100]
        r = slow(s, f"{BASE}/wp-json/wc/store/products?"
                     f"include={','.join(map(str, chunk))}&per_page=100")
        if r and r.status_code == 200:
            for x in r.json():
                m[str(x["id"])] = {"name": x["name"], "slug": x["slug"],
                                   "price": x["prices"]["price"]}
        print(f"  {i + len(chunk)}/{len(todo)} 累计 {len(m)}")
        META.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(1.5)

    psd = [k for k, v in m.items() if re.search(r"\bPSD|Photoshop", v["name"], re.I)]
    print(f"\n★ 总计 {len(m)}，含 PSD 的 {len(psd)}")
    Path("kat_psd_ids.json").write_text(json.dumps(psd), encoding="utf-8")


def dl():
    ids = json.loads(Path("kat_psd_ids.json").read_text())
    m = json.loads(META.read_text())
    done = json.loads(RES.read_text()) if RES.exists() else {}
    print(f"待下载 {len(ids)}")
    s = sess()
    OUT.mkdir(exist_ok=True)
    ok = fail = 0
    for n, pid in enumerate(ids, 1):
        if pid in done and done[pid].get("file"):
            continue
        r = slow(s, f"{BASE}/?download_free_product={pid}", allow_redirects=False)
        loc = (r.headers.get("location") or "") if r else ""
        done[pid] = {"name": m.get(pid, {}).get("name", ""), "url": loc}
        if not loc:
            fail += 1
            if n % 30 == 0:
                print(f"  {n}/{len(ids)} ok={ok} fail={fail}")
            RES.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(2.5)
            continue
        fm = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
        fname = fm.group(1) if fm else f"{pid}.zip"
        safe = re.sub(r"[^\w.\-]+", "_", f"{pid}_{fname}")[:120]
        dest = OUT / safe
        done[pid]["file"] = safe
        if not (dest.exists() and dest.stat().st_size > 2000):
            try:
                rr = s.get(loc, timeout=300, allow_redirects=True)
                if rr.status_code >= 400 or len(rr.content) < 2000:
                    raise RuntimeError("bad")
                dest.write_bytes(rr.content)
                note = ""
                if safe.lower().endswith(".zip"):
                    try:
                        with zipfile.ZipFile(dest) as z:
                            psd = [x for x in z.namelist() if x.lower().endswith(".psd")]
                            z.extractall(OUT / dest.stem)
                            if psd:
                                note = f" ★{len(psd)}PSD"
                    except Exception:
                        pass
                print(f"  {n:>4} OK {len(rr.content)//1024:>6}KB {safe[:48]}{note}")
            except Exception as e:
                fail += 1
                print(f"  {n:>4} FAIL {type(e).__name__} {safe[:45]}")
        ok += 1
        RES.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        time.sleep(2.5)
    print(f"\n完成 ok={ok} fail={fail}")


if __name__ == "__main__":
    meta() if (sys.argv[1] if len(sys.argv) > 1 else "meta") == "meta" else dl()