#!/usr/bin/env python3
"""zero_fetch.py —— 通用下载器：读 zero_<tag>_links.json，按类型分流"""
import argparse
import json
import re
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
_lock = threading.Lock()
stat = {"ok": 0, "fail": 0, "files": 0}


def cat_of(ext):
    e = ext.lower()
    if e == ".psd": return "psd"
    if e == ".pdf": return "pdf"
    if e in (".doc", ".docx", ".rtf", ".odt"): return "doc"
    if e in (".xls", ".xlsx", ".csv"): return "xls"
    if e in (".jpg", ".jpeg", ".png", ".gif", ".ttf", ".otf", ".ai", ".svg", ".eps"): return "img"
    return "other"


def worker(args):
    base, pid, info, outdir = args
    link = info.get("link")
    if not link:
        with _lock: stat["fail"] += 1
        return
    name = info.get("name", pid)
    safe = re.sub(r"[^\w.\-]+", "_", name)[:90]
    mark = outdir / "_done" / (safe + ".mk")
    if mark.exists():
        with _lock: stat["ok"] += 1
        return

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for attempt in range(4):
        try:
            r = s.get(link, timeout=900, allow_redirects=True)
            if r.status_code != 200 or len(r.content) < 600:
                raise RuntimeError(f"{r.status_code}/{len(r.content)}")
            n = 0
            if r.content[:2] == b"PK":
                tmp = outdir / "_tmp" / (safe + ".zip")
                tmp.parent.mkdir(parents=True, exist_ok=True)
                tmp.write_bytes(r.content)
                try:
                    with zipfile.ZipFile(tmp) as z:
                        for m in z.namelist():
                            if m.endswith("/"):
                                continue
                            d = outdir / cat_of(Path(m).suffix)
                            d.mkdir(parents=True, exist_ok=True)
                            try:
                                data = z.read(m)
                            except Exception:
                                continue
                            fn = re.sub(r"[^\w.\-]+", "_", Path(m).name)[:120]
                            if not fn:
                                continue
                            dst = d / fn
                            if dst.exists():
                                dst = d / (safe[:24] + "__" + fn)
                            dst.write_bytes(data)
                            n += 1
                    tmp.unlink()
                except Exception:
                    pass
            else:
                ct = r.headers.get("content-type", "").lower()
                ext = (".pdf" if "pdf" in ct or r.content[:4] == b"%PDF"
                       else "." + ct.split("/")[-1].split(";")[0][:5] if ct.startswith("image/")
                       else ".bin")
                d = outdir / cat_of(ext)
                d.mkdir(parents=True, exist_ok=True)
                (d / (safe + ext)).write_bytes(r.content)
                n = 1
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(str(n))
            with _lock:
                stat["ok"] += 1
                stat["files"] += n
                if stat["ok"] % 10 == 0:
                    print(f"  ok={stat['ok']} fail={stat['fail']} files={stat['files']}", flush=True)
            return
        except Exception:
            if attempt == 3:
                with _lock: stat["fail"] += 1
                return
            time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()

    outdir = Path(f"./zero_{a.tag}")
    for sub in ["psd", "pdf", "doc", "xls", "img", "other", "_done", "_tmp"]:
        (outdir / sub).mkdir(parents=True, exist_ok=True)

    data = json.loads(Path(f"zero_{a.tag}_links.json").read_text(encoding="utf-8"))
    items = [(a.base, k, v, outdir) for k, v in data.items() if v.get("link")]
    print(f"待下载 {len(items)}")
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(worker, it) for it in items]
        for _ in as_completed(futs):
            pass
    print(f"\n完成 ok={stat['ok']} fail={stat['fail']} files={stat['files']}")
    for d in ["psd", "pdf", "doc", "xls", "img", "other"]:
        p = outdir / d
        n = len(list(p.glob("*"))) if p.exists() else 0
        sz = sum(f.stat().st_size for f in p.glob("*") if f.is_file()) if p.exists() else 0
        if n:
            print(f"  {d:6s} {n:>4} 个 {sz / 1048576:>7.0f} MB")


if __name__ == "__main__":
    main()