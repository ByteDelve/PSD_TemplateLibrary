#!/usr/bin/env python3
"""
wpm_harvest.py —— 抓 WordPress 媒体库里公开的 PSD/ZIP 压缩包

这些文件在 wp-content/uploads/ 下，不受 woocommerce_uploads 的 .htaccess 保护，
只要出现在媒体库条目里就能直接下载。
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
    "https://allpsdtemplates.com",
    "https://roposh.com",
    "https://mr-verify.net",
    "https://mytempl.cc",
    "https://katempl.cc",
    "https://gotempl.cc",
    "https://pretempl.cc",
    "https://idprolab.com",
    "https://quickedit.is",
]

OUT = Path("./wpm_pool")
ARCHIVE = re.compile(r"\.(psd|zip|rar|7z|ai|tif)$", re.I)


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)
    manifest = {}

    for base in SITES:
        host = re.sub(r"^https?://", "", base)
        print(f"\n{'=' * 62}\n{host}")
        found = []
        page = 1
        while page <= 60:
            try:
                r = s.get(f"{base}/wp-json/wp/v2/media?per_page=100&page={page}"
                          f"&_fields=id,source_url,mime_type,title", timeout=60)
            except Exception as e:
                print(f"  p{page} ERR {type(e).__name__}"); break
            if r.status_code != 200:
                if page == 1:
                    print(f"  媒体库不可读: {r.status_code}")
                break
            try:
                items = r.json()
            except Exception:
                break
            if not items:
                break
            for x in items:
                u = x.get("source_url", "")
                if ARCHIVE.search(u):
                    found.append({"id": x["id"], "url": u,
                                  "title": (x.get("title") or {}).get("rendered", "")[:60]})
            if page % 10 == 0:
                print(f"  p{page} 累计 {len(found)}", flush=True)
            if len(items) < 100:
                break
            page += 1
            time.sleep(0.8)

        print(f"  ★ {len(found)} 个压缩包")
        manifest[host] = found

        # 下载
        sub = OUT / host.replace(".", "_")
        sub.mkdir(exist_ok=True)
        got = 0
        for f in found:
            url = f["url"]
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
                                for m in psds[:8]:
                                    try:
                                        z.extract(m, sub / dest.stem)
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                    print(f"    ✓ {len(rr.content)//1024:>6}KB PSD={npsd} {name[:56]}",
                          flush=True)
                    break
                except Exception as e:
                    if attempt == 2:
                        print(f"    ✗ {name[:50]} {type(e).__name__}")
                    time.sleep(3)
            time.sleep(0.3)
        print(f"  -> 下载 {got}/{len(found)}")
        time.sleep(1.5)

    Path("wpm_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()