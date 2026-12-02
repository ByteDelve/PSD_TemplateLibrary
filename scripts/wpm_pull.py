#!/usr/bin/env python3
"""wpm_pull.py —— 直取媒体库压缩包（简化版，带完整报错）"""
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./wpm_pool")

SITES = [
    "https://roposh.com",
    "https://mr-verify.net",
    "https://allpsdtemplates.com",
    "https://idprolab.com",
    "https://quickedit.is",
    "https://mytempl.cc",
    "https://katempl.cc",
    "https://gotempl.cc",
    "https://pretempl.cc",
    "https://datempl.cc",
    "https://intempl.cc",
    "https://shotempl.cc",
    "https://extempl.cc",
]

TERMS = ["zip", "psd", "rar", "7z", "passport", "licen", "driv", "visa",
         "ssn", "bank", "bill", "diploma", "certificate", "template", "id"]
ARCH = re.compile(r"\.(psd|zip|rar|7z)$", re.I)


def get(s, url, tries=4, **kw):
    for i in range(tries):
        try:
            return s.get(url, timeout=120, **kw)
        except Exception:
            time.sleep(4 + i * 2)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)
    manifest = {}

    for base in SITES:
        host = re.sub(r"^https?://", "", base)
        print(f"\n=== {host}", flush=True)
        urls = {}
        for term in TERMS:
            r = get(s, f"{base}/wp-json/wp/v2/media?search={term}&per_page=100")
            if not r:
                print(f"  {term}: 请求失败", flush=True); continue
            if r.status_code != 200:
                print(f"  {term}: {r.status_code}", flush=True); continue
            try:
                items = r.json()
            except Exception:
                print(f"  {term}: 非 JSON", flush=True); continue
            n = 0
            for x in items:
                u = x.get("source_url") or ""
                if ARCH.search(u):
                    urls[u] = 1
                    n += 1
            if n:
                print(f"  {term:12s} +{n}  累计 {len(urls)}", flush=True)
            time.sleep(0.3)

        print(f"  ★ {host}: {len(urls)} 个压缩包", flush=True)
        manifest[host] = sorted(urls)

        sub = OUT / host.replace(".", "_")
        sub.mkdir(exist_ok=True)
        got = psd_n = 0
        for url in sorted(urls):
            name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
            dest = sub / name
            if dest.exists() and dest.stat().st_size > 1000:
                got += 1
                continue
            rr = get(s, url, tries=3)
            if not rr or rr.status_code != 200 or len(rr.content) < 500:
                print(f"    ✗ {name[:56]}", flush=True)
                continue
            dest.write_bytes(rr.content)
            got += 1
            count = 0
            if name.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(dest) as z:
                        psds = [m for m in z.namelist() if m.lower().endswith(".psd")]
                        count = len(psds)
                        for m in psds[:10]:
                            try:
                                z.extract(m, sub / dest.stem)
                            except Exception:
                                pass
                        if not psds:
                            import shutil
                            shutil.rmtree(sub / dest.stem, ignore_errors=True)
                except Exception:
                    pass
            psd_n += count
            print(f"    ✓ {len(rr.content)//1024:>6}KB PSD={count} {name[:56]}", flush=True)
            time.sleep(0.2)
        print(f"  -> {host}: 下载 {got}/{len(urls)}，解出 PSD {psd_n}", flush=True)
        time.sleep(1)

    Path("wpm_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()