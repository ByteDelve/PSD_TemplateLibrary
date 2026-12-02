#!/usr/bin/env python3
"""wpm_pull_cache.py —— 从扫描缓存里取新 URL 并下载（不等全量扫完）"""
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./wpm_pool2")


def fetch(s, url, tries=2):
    for i in range(tries):
        try:
            return s.get(url, timeout=90)
        except Exception:
            time.sleep(3)
    return None


def main():
    cache = json.loads(Path("wpm_scan_cache.json").read_text(encoding="utf-8"))
    bysite = {}
    for key, urls in cache.items():
        base = key.split("|")[0]
        bysite.setdefault(base, set()).update(urls)

    seen = set()
    for mf in ["wpm_manifest.json", "wpm_manifest2.json"]:
        p = Path(mf)
        if p.exists():
            try:
                for v in json.loads(p.read_text(encoding="utf-8")).values():
                    seen |= set(v)
            except Exception:
                pass

    tasks = []
    for base, urls in bysite.items():
        new = urls - seen
        if not new:
            continue
        print(f"{base:30s} 命中 {len(urls):>4} 新 {len(new):>4}")
        sub = OUT / re.sub(r"^https?://", "", base).replace(".", "_")
        sub.mkdir(parents=True, exist_ok=True)
        for u in sorted(new):
            tasks.append((u, sub))

    print(f"\n待下载 {len(tasks)}")
    ok = psd_n = 0
    for i, (url, sub) in enumerate(tasks, 1):
        name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
        dest = sub / name
        if dest.exists() and dest.stat().st_size > 1000:
            ok += 1
            continue
        s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
        rr = fetch(s, url)
        if not rr or rr.status_code != 200 or len(rr.content) < 500:
            continue
        dest.write_bytes(rr.content)
        ok += 1
        cnt = 0
        if name.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(dest) as z:
                    psds = [m for m in z.namelist() if m.lower().endswith(".psd")]
                    cnt = len(psds)
                    for m in psds[:12]:
                        try:
                            z.extract(m, sub / dest.stem)
                        except Exception:
                            pass
                    if not psds:
                        import shutil
                        shutil.rmtree(sub / dest.stem, ignore_errors=True)
                    else:
                        dest.unlink()
            except Exception:
                pass
        psd_n += cnt
        print(f"  {i:>3}/{len(tasks)} ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:50]}",
              flush=True)
        time.sleep(0.1)
    print(f"\n完成 ok={ok} PSD={psd_n}")


if __name__ == "__main__":
    main()