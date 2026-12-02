#!/usr/bin/env python3
"""
mr_fetch_all.py —— 保留全部文件（PSD + PDF + DOC + XLS），不只 PSD

输出按类型分目录：
  mv_all/psd/      .psd
  mv_all/pdf/      .pdf
  mv_all/doc/      .doc .docx .rtf
  mv_all/xls/      .xls .xlsx .csv
  mv_all/img/      .jpg .png .ttf .otf 等
  mv_all/other/    其余
"""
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
OUT = Path("./mv_all")
_lock = threading.Lock()
stat = {"ok": 0, "fail": 0, "files": 0, "mb": 0}

CATPRIORITY = [".psd", ".pdf", ".docx", ".doc", ".rtf", ".xlsx", ".xls", ".csv",
               ".jpg", ".jpeg", ".png", ".ttf", ".otf", ".ai", ".svg", ".zip"]


def cat_of(ext):
    e = ext.lower()
    if e == ".psd": return "psd"
    if e == ".pdf": return "pdf"
    if e in (".doc", ".docx", ".rtf", ".odt"): return "doc"
    if e in (".xls", ".xlsx", ".csv"): return "xls"
    if e in (".jpg", ".jpeg", ".png", ".gif", ".ttf", ".otf", ".ai", ".svg", ".eps"): return "img"
    return "other"


def worker(item):
    pid, info = item
    link = info.get("link")
    if not link:
        with _lock: stat["fail"] += 1
        return
    name = info.get("name", pid)
    safe = re.sub(r"[^\w.\-]+", "_", name)[:90]
    marker = OUT / "_done" / (safe + ".mark")
    if marker.exists():
        with _lock: stat["ok"] += 1
        return

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    for attempt in range(3):
        try:
            r = s.get(link, timeout=400, allow_redirects=True)
            if r.status_code != 200 or len(r.content) < 800:
                raise RuntimeError(f"{r.status_code}/{len(r.content)}")
            nfiles = 0
            if r.content[:2] == b"PK":
                # zip：全量解出并按类型分流
                tmp = OUT / "_tmp" / (safe + ".zip")
                tmp.parent.mkdir(parents=True, exist_ok=True)
                tmp.write_bytes(r.content)
                try:
                    with zipfile.ZipFile(tmp) as z:
                        for member in z.namelist():
                            if member.endswith("/"):
                                continue
                            ext = Path(member).suffix
                            d = OUT / cat_of(ext)
                            d.mkdir(parents=True, exist_ok=True)
                            try:
                                data = z.read(member)
                            except Exception:
                                continue
                            fn = re.sub(r"[^\w.\-]+", "_", Path(member).name)[:120]
                            if not fn:
                                continue
                            # 同名冲突加前缀
                            dst = d / fn
                            if dst.exists():
                                dst = d / (safe[:30] + "__" + fn)
                            dst.write_bytes(data)
                            nfiles += 1
                    tmp.unlink()
                except Exception:
                    pass
            else:
                # 单文件：按 content-type / 后缀
                ct = r.headers.get("content-type", "").lower()
                if "pdf" in ct or r.content[:4] == b"%PDF":
                    ext = ".pdf"
                elif ct.startswith("image/"):
                    ext = "." + ct.split("/")[-1].split(";")[0][:5]
                else:
                    ext = ".bin"
                d = OUT / cat_of(ext)
                d.mkdir(parents=True, exist_ok=True)
                dst = d / (safe + ext)
                dst.write_bytes(r.content)
                nfiles = 1
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(str(nfiles))
            with _lock:
                stat["ok"] += 1
                stat["files"] += nfiles
                stat["mb"] += len(r.content) // 1048576
                if stat["ok"] % 25 == 0:
                    print(f"  ok={stat['ok']} fail={stat['fail']} "
                          f"files={stat['files']} {stat['mb']}MB", flush=True)
            return
        except Exception as e:
            if attempt == 2:
                with _lock: stat["fail"] += 1
                return
            time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    for sub in ["psd", "pdf", "doc", "xls", "img", "other", "_done", "_tmp"]:
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    data = json.loads(LINKS.read_text(encoding="utf-8"))
    items = [(k, v) for k, v in data.items() if v.get("link")]
    print(f"待处理 {len(items)}")
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(worker, it) for it in items]
        for _ in as_completed(futs):
            pass
    print(f"\n完成 ok={stat['ok']} fail={stat['fail']} 解出文件={stat['files']} "
          f"{stat['mb']}MB")
    for d in ["psd", "pdf", "doc", "xls", "img", "other"]:
        p = OUT / d
        n = len(list(p.glob("*"))) if p.exists() else 0
        sz = sum(f.stat().st_size for f in p.glob("*") if f.is_file()) if p.exists() else 0
        print(f"  {d:6s} {n:>5} 个  {sz / 1048576:.0f} MB")


if __name__ == "__main__":
    main()