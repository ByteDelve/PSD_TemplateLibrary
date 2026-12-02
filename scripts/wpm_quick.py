#!/usr/bin/env python3
"""
wpm_quick.py —— 快速版：主力站 × 证件关键词，直接下载

与全量扫描并行运行，互不干扰（不同的缓存文件与输出目录）。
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
OUT = Path("./wpm_pool3")
ARCH = re.compile(r"\.(psd|zip|rar|7z)$", re.I)

SITES = ["https://mr-verify.net", "https://roposh.com", "https://datempl.cc",
         "https://mytempl.cc"]

TERMS = ["passport", "licen", "driv", "idcard", "id-card", "visa", "ssn",
         "holo", "uv", "front", "back", "temp", "1200", "blank"]


def fetch(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code in (429, 503, 520, 522):
                time.sleep(5 + i * 4); continue
            return r
        except Exception:
            time.sleep(3)
    return None


def main():
    OUT.mkdir(exist_ok=True)
    seen = set()
    for mf in ["wpm_manifest.json"]:
        if Path(mf).exists():
            try:
                for v in json.loads(Path(mf).read_text(encoding="utf-8")).values():
                    seen |= set(v)
            except Exception:
                pass

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    found = {}
    for base in SITES:
        urls = set()
        for term in TERMS:
            r = fetch(s, f"{base}/wp-json/wp/v2/media?search={term}&per_page=100")
            if r and r.status_code == 200:
                try:
                    for x in r.json():
                        u = x.get("source_url") or ""
                        if ARCH.search(u):
                            urls.add(u)
                except Exception:
                    pass
            time.sleep(0.3)
        found[base] = urls
        print(f"{base:28s} 命中 {len(urls):>3}  新 {len(urls - seen):>3}", flush=True)

    total = 0
    for base, urls in found.items():
        new = urls - seen
        if not new:
            continue
        sub = OUT / re.sub(r"^https?://", "", base).replace(".", "_")
        sub.mkdir(exist_ok=True)
        for u in sorted(new):
            name = re.sub(r"[^\w.\-]+", "_", u.split("/")[-1])[:120]
            dest = sub / name
            if dest.exists() and dest.stat().st_size > 1000:
                continue
            rr = fetch(s, u, tries=2)
            if not rr or rr.status_code != 200 or len(rr.content) < 500:
                continue
            dest.write_bytes(rr.content)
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
                except Exception:
                    pass
            total += cnt
            print(f"  ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:54]}", flush=True)
    print(f"\n新解出 PSD {total} 个")


if __name__ == "__main__":
    main()