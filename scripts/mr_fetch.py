#!/usr/bin/env python3
"""mr_fetch.py —— 阶段二：并行下载已拿到的 download_file 链接"""
import argparse
import json
import re
import shutil
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
LINKS = Path("mv_links.json")
OUT = Path("./mv_pool")
_lock = threading.Lock()
stat = {"ok": 0, "fail": 0, "psd": 0, "bytes": 0}


def worker(item):
    pid, info = item
    link = info.get("link")
    if not link:
        with _lock:
            stat["fail"] += 1
        return None
    name = info.get("name", pid)
    safe = re.sub(r"[^\w.\-]+", "_", name)[:100]
    marker = OUT / (safe + ".done")
    if marker.exists():
        with _lock:
            stat["ok"] += 1
        return None

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for attempt in range(3):
        try:
            r = s.get(link, timeout=400, allow_redirects=True)
            if r.status_code != 200 or len(r.content) < 1500:
                raise RuntimeError(f"{r.status_code}/{len(r.content)}")
            ext = ".zip" if r.content[:2] == b"PK" else ".bin"
            dest = OUT / (safe + ext)
            dest.write_bytes(r.content)
            npsd = 0
            if ext == ".zip":
                try:
                    with zipfile.ZipFile(dest) as z:
                        psds = [x for x in z.namelist() if x.lower().endswith(".psd")]
                        npsd = len(psds)
                        for p in psds:
                            try:
                                z.extract(p, OUT / safe)
                            except Exception:
                                pass
                    dest.unlink()
                    if not npsd:
                        shutil.rmtree(OUT / safe, ignore_errors=True)
                except Exception:
                    pass
            marker.write_text(str(npsd))
            with _lock:
                stat["ok"] += 1
                stat["psd"] += npsd
                stat["bytes"] += len(r.content)
                if stat["ok"] % 20 == 0:
                    print(f"  ok={stat['ok']} fail={stat['fail']} psd={stat['psd']} "
                          f"{stat['bytes'] // 1048576}MB", flush=True)
            return safe
        except Exception as e:
            if attempt == 2:
                with _lock:
                    stat["fail"] += 1
                return None
            time.sleep(3)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    data = json.loads(LINKS.read_text(encoding="utf-8"))
    items = [(k, v) for k, v in data.items() if v.get("link")]
    print(f"待下载 {len(items)}")
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(worker, it) for it in items]
        for _ in as_completed(futs):
            pass
    print(f"\n完成 ok={stat['ok']} fail={stat['fail']} PSD={stat['psd']} "
          f"{stat['bytes'] // 1048576}MB")


if __name__ == "__main__":
    main()