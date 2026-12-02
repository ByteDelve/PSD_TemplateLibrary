#!/usr/bin/env python3
"""
fast_dl.py —— 并发下载（6 线程），显著提速

对指定站点的 PSD 产品 id 列表：
  1. 并发解析 dropbox 直链
  2. 并发下载 + 解压
断点续传靠 output 目录里已有文件判断。
"""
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
_stat = {"ok": 0, "fail": 0, "psd": 0}


def sess():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def run(args):
    base, pid, outdir, resolved = args
    s = sess()
    key = str(pid)
    prev = resolved.get(key, {})
    loc = prev.get("url")

    if not loc:
        for attempt in range(3):
            try:
                r = s.get(f"{base}/?download_free_product={pid}",
                          timeout=50, allow_redirects=False)
                if r.status_code in (429, 520, 522):
                    time.sleep(4 + attempt * 4); continue
                loc = r.headers.get("location") or ""
                break
            except Exception:
                time.sleep(3)
        if loc:
            with _lock:
                resolved[key] = {"url": loc, "name": prev.get("name", "")}

    if not loc:
        with _lock:
            _stat["fail"] += 1
        return None

    m = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
    fname = m.group(1) if m else f"{pid}.zip"
    safe = re.sub(r"[^\w.\-]+", "_", f"{pid}_{fname}")[:120]
    dest = outdir / safe

    if not (dest.exists() and dest.stat().st_size > 2000):
        for attempt in range(3):
            try:
                rr = s.get(loc, timeout=300, allow_redirects=True)
                if rr.status_code >= 400 or len(rr.content) < 2000:
                    raise RuntimeError("bad")
                dest.write_bytes(rr.content)
                npsd = 0
                if safe.lower().endswith(".zip"):
                    ext = outdir / dest.stem
                    try:
                        with zipfile.ZipFile(dest) as z:
                            names = z.namelist()
                            psd = [x for x in names if x.lower().endswith(".psd")]
                            npsd = len(psd)
                            # 只解出 PSD，其余（字体/图片/文档）丢弃以省空间
                            for member in psd:
                                try:
                                    z.extract(member, ext)
                                except Exception:
                                    pass
                    except Exception:
                        pass
                    # 丢弃 zip 与非 PSD 残留
                    try:
                        dest.unlink()
                    except Exception:
                        pass
                    if not npsd:
                        import shutil
                        shutil.rmtree(ext, ignore_errors=True)
                with _lock:
                    _stat["ok"] += 1
                    _stat["psd"] += npsd
                    if _stat["ok"] % 10 == 0:
                        print(f"  ok={_stat['ok']} fail={_stat['fail']} "
                              f"psd={_stat['psd']}", flush=True)
                return safe
            except Exception as e:
                if attempt == 2:
                    with _lock:
                        _stat["fail"] += 1
                    return None
                time.sleep(2)
    else:
        with _lock:
            _stat["ok"] += 1
    return safe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--meta", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--resolved", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()

    ids = json.loads(Path(a.ids).read_text())
    meta = json.loads(Path(a.meta).read_text()) if a.meta and Path(a.meta).exists() else {}
    res_path = Path(a.resolved)
    resolved = json.loads(res_path.read_text()) if res_path.exists() else {}
    outdir = Path(a.out)
    outdir.mkdir(exist_ok=True)

    print(f"{len(ids)} 个 id，{a.workers} 线程 -> {outdir}")
    tasks = [(a.base, i, outdir, resolved) for i in ids]
    done = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(run, t) for t in tasks]
        for f in as_completed(futs):
            done += 1
            if done % 25 == 0:
                res_path.write_text(json.dumps(resolved, ensure_ascii=False), encoding="utf-8")
                print(f"  进度 {done}/{len(ids)}", flush=True)

    res_path.write_text(json.dumps(resolved, ensure_ascii=False), encoding="utf-8")
    print(f"\n完成 ok={_stat['ok']} fail={_stat['fail']} 解出PSD={_stat['psd']}")


if __name__ == "__main__":
    main()