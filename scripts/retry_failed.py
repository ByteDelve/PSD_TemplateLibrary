#!/usr/bin/env python3
"""
retry_failed.py —— 对 SSL reset 的失败项换代理重试

URnetwork 免费节点会偶发 RST，换一条凭据（新出口）基本就能过。
每失败一次就重建代理，最多 4 轮。
"""

import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

sys.path.insert(0, str(Path(__file__).parent))
from urnetwork_proxy import create_proxy

OUT = Path("./psd_pool")
RETRIES = 4


def resolve_all(sess, tasks):
    """补解析之前 NO-LOC 的项"""
    fixed = 0
    for t in tasks:
        if t["url"]:
            continue
        url = f"{t['site']}?download_free_product={t['pid']}"
        base = {"mytempl": "https://mytempl.cc", "katempl": "https://katempl.cc",
                "shotempl": "https://www.shotempl.pro"}[t["site"]]
        real = f"{base}?download_free_product={t['pid']}"
        try:
            r = sess.get(real, timeout=30, allow_redirects=False)
            loc = r.headers.get("location") or ""
            if loc:
                t["url"] = loc
                m = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
                t["file"] = m.group(1) if m else t["file"]
                fixed += 1
        except Exception:
            pass
    return fixed


def fetch(sess, url, dest):
    r = sess.get(url, timeout=180, allow_redirects=True)
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}")
    if len(r.content) < 1000:
        raise RuntimeError(f"too small {len(r.content)}")
    dest.write_bytes(r.content)
    return len(r.content)


def main():
    tasks = json.loads(Path("free_list.json").read_text(encoding="utf-8"))
    print(f"清单 {len(tasks)} 项，有直链 {sum(1 for t in tasks if t['url'])}")

    proxy = create_proxy(cc="us")["socks_url"]
    sess = curl_cffi.Session(proxy=proxy, impersonate="chrome")

    n = resolve_all(sess, tasks)
    print(f"补解析 {n} 项")
    Path("free_list.json").write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = 0
    for t in tasks:
        if not t["url"]:
            continue
        safe = re.sub(r"[^\w.\-]+", "_", f"{t['site']}_{t['pid']}_{t['file'] or 'pkg.zip'}")[:120]
        dest = OUT / safe
        if dest.exists() and dest.stat().st_size > 5000:
            continue

        for attempt in range(1, RETRIES + 1):
            try:
                size = fetch(sess, t["url"], dest)
                ok += 1
                extra = ""
                if safe.endswith(".zip"):
                    try:
                        with zipfile.ZipFile(dest) as z:
                            psd = [x for x in z.namelist() if x.lower().endswith(".psd")]
                            z.extractall(OUT / dest.stem)
                            if psd:
                                extra = f"  ★ {len(psd)} PSD: {psd[0][:50]}"
                    except Exception:
                        pass
                print(f"OK   {safe[:66]} {size//1024}KB{extra}")
                break
            except Exception as e:
                if attempt == RETRIES:
                    print(f"FAIL {safe[:60]} — {type(e).__name__}")
                    break
                print(f"     retry {attempt} {type(e).__name__}，换代理…")
                time.sleep(2)
                try:
                    proxy = create_proxy(cc="us")["socks_url"]
                    sess = curl_cffi.Session(proxy=proxy, impersonate="chrome")
                except Exception:
                    pass

    print(f"\n本轮成功 {ok} 项")


if __name__ == "__main__":
    main()