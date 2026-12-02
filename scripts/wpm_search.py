#!/usr/bin/env python3
"""
wpm_search.py —— 用 search 参数穷举媒体库里的压缩包

媒体库默认列表很小，但 ?search= 能命中全部带该词的文件名。
用一组高覆盖关键词轮询，再按 URL 去重。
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

SITES = [
    "https://roposh.com",
    "https://mr-verify.net",
    "https://allpsdtemplates.com",
    "https://idprolab.com",
    "https://quickedit.is",
    "https://mytempl.cc",
    "https://katempl.cc",
]

TERMS = [
    "zip", "psd", "passport", "license", "licence", "driving", "driv",
    "id", "card", "visa", "ssn", "social", "bank", "statement", "bill",
    "utility", "diploma", "certificate", "birth", "marriage", "template",
    "usa", "uk", "canada", "australia", "germany", "france", "spain",
    "italy", "russia", "china", "india", "japan", "mexico", "brazil",
    "pakistan", "nigeria", "myanmar", "uae", "turkey", "poland",
]

OUT = Path("./wpm_pool")
ARCHIVE = re.compile(r"\.(psd|zip|rar|7z)$", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)
    manifest = {}

    for base in SITES:
        host = re.sub(r"^https?://", "", base)
        print(f"\n{'=' * 62}\n{host}", flush=True)
        urls = {}
        for term in TERMS:
            try:
                r = s.get(f"{base}/wp-json/wp/v2/media?search={term}"
                          f"&per_page=100", timeout=60)
            except Exception:
                continue
            if r.status_code != 200:
                continue
            try:
                items = r.json()
            except Exception:
                continue
            for x in items:
                u = x.get("source_url", "")
                if ARCHIVE.search(u):
                    urls[u] = x.get("title", {}).get("rendered", "")[:60]
            time.sleep(0.35)
            if len(urls) and term in ("zip", "psd") :
                print(f"  search={term:12s} 累计 {len(urls)}", flush=True)

        print(f"  ★ 去重后 {len(urls)} 个压缩包", flush=True)
        manifest[host] = list(urls.keys())

        sub = OUT / host.replace(".", "_")
        sub.mkdir(exist_ok=True)
        got = 0
        for url in sorted(urls):
            name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
            dest = sub / name
            if dest.exists() and dest.stat().st_size > 1000:
                got += 1
                continue
            for attempt in range(3):
                try:
                    rr = s.get(url, timeout=600, allow_redirects=True)
                    if rr.status_code != 200 or len(rr.content) < 800:
                        raise RuntimeError(f"{rr.status_code}/{len(rr.content)}")
                    dest.write_bytes(rr.content)
                    got += 1
                    npsd = 0
                    if name.lower().endswith(".zip"):
                        try:
                            with zipfile.ZipFile(dest) as z:
                                psds = [m for m in z.namelist()
                                        if m.lower().endswith(".psd")]
                                npsd = len(psds)
                                for m in psds[:10]:
                                    try:
                                        z.extract(m, sub / dest.stem)
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                    print(f"    ✓ {len(rr.content)//1024:>6}KB PSD={npsd} {name[:58]}",
                          flush=True)
                    break
                except Exception as e:
                    if attempt == 2:
                        print(f"    ✗ {name[:52]} {type(e).__name__}", flush=True)
                    time.sleep(3)
            time.sleep(0.25)
        print(f"  -> 下载 {got}/{len(urls)}", flush=True)
        time.sleep(1.5)

    Path("wpm_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()