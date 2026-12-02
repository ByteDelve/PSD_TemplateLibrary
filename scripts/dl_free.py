#!/usr/bin/env python3
"""
dl_free.py —— 用 URnetwork 免费代理抓 mytempl / katempl / shotempl 的免费项

流程：
  1. 起一个 us 代理（bringyour guest 网络）
  2. 抓三个站首页，提取 ?download_free_product= 列表
  3. 逐个解析 302 → Dropbox 直链，下载 zip
  4. 解压到 ./psd_pool/，按扩展名分类（.psd / .pdf / .docx / ...）

用法：
  python dl_free.py                 # 全量
  python dl_free.py --dry           # 只列清单不下载
  python dl_free.py --only psd      # 只要含 psd 的包
"""

import argparse
import io
import os
import re
import sys
import zipfile
from pathlib import Path

try:
    import curl_cffi
except ImportError:
    sys.exit("缺少依赖：pip install curl_cffi")

sys.path.insert(0, str(Path(__file__).parent))
from urnetwork_proxy import create_proxy   # noqa: E402

SITES = [
    ("mytempl", "https://mytempl.cc/"),
    ("katempl", "https://katempl.cc/"),
    ("shotempl", "https://www.shotempl.pro/"),
]
OUT = Path("./psd_pool")
UA_SESSION_KW = dict(impersonate="chrome")


def get_session(proxy_url=""):
    return curl_cffi.Session(proxy=proxy_url or None, **UA_SESSION_KW)


def collect_ids(sess, base_url):
    r = sess.get(base_url, timeout=40)
    if r.status_code >= 400:
        print(f"  ! {base_url} -> {r.status_code}")
        return []
    ids = sorted(set(re.findall(r"\?download_free_product=(\d+)", r.text)))
    print(f"  {base_url} -> {len(ids)} 个免费项")
    return ids


def resolve_dropbox(sess, site_url, pid):
    url = f"{site_url}?download_free_product={pid}"
    try:
        r = sess.head(url, timeout=30, allow_redirects=False)
        loc = r.headers.get("location") or r.headers.get("Location") or ""
        if not loc and r.status_code == 200:
            r2 = sess.get(url, timeout=30, allow_redirects=False)
            loc = r2.headers.get("location") or ""
        return loc
    except Exception as e:
        print(f"    ! resolve {pid} 失败: {type(e).__name__}")
        return ""


def download(sess, url, dest: Path):
    try:
        r = sess.get(url, timeout=120, allow_redirects=True)
        if r.status_code >= 400:
            print(f"    ! HTTP {r.status_code}")
            return None
        dest.write_bytes(r.content)
        return len(r.content)
    except Exception as e:
        print(f"    ! 下载失败: {type(e).__name__} {str(e)[:100]}")
        return None


def unzip_to(src: Path, outdir: Path):
    try:
        with zipfile.ZipFile(src) as z:
            names = z.namelist()
            z.extractall(outdir)
            return names
    except Exception as e:
        print(f"    ! 解压失败: {type(e).__name__}")
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--only", default="", help="只要包含该扩展名的包，如 psd")
    ap.add_argument("--cc", default="us")
    args = ap.parse_args()

    print("[0] 建立代理…")
    p = create_proxy(cc=args.cc)
    proxy = p["socks_url"]
    print("    ", p["location"], "->", proxy.split("@")[-1])

    sess = get_session(proxy)
    OUT.mkdir(exist_ok=True)

    tasks = []
    for name, url in SITES:
        print(f"[1] {name}")
        for pid in collect_ids(sess, url):
            loc = resolve_dropbox(sess, url.rstrip("/"), pid)
            fname = ""
            if loc:
                m = re.search(r"/([^/?]+\.(?:zip|rar|7z|psd|pdf|docx?))(?:\?|$)", loc)
                fname = m.group(1) if m else ""
            tasks.append({"site": name, "pid": pid, "url": loc, "file": fname})
            print(f"    {pid:>8}  {'OK' if loc else 'NO-LOC'}  {fname[:70]}")

    print(f"\n[2] 共 {len(tasks)} 项，有直链 {sum(1 for t in tasks if t['url'])} 项")
    if args.dry:
        Path("free_list.json").write_text(
            __import__("json").dumps(tasks, ensure_ascii=False, indent=2), encoding="utf-8")
        print("已写入 free_list.json")
        return

    ok = fail = 0
    for t in tasks:
        if not t["url"]:
            fail += 1
            continue
        if args.only and args.only.lower() not in (t["file"] + t["url"]).lower():
            continue
        safe = re.sub(r"[^\w.\-]+", "_", f"{t['site']}_{t['pid']}_{t['file'] or 'pkg.zip'}")[:120]
        dest = OUT / safe
        print(f"[3] {safe}")
        size = download(sess, t["url"], dest)
        if size:
            ok += 1
            print(f"    {size / 1024:.0f} KB")
            if safe.endswith(".zip"):
                names = unzip_to(dest, OUT / dest.stem)
                psd = [n for n in names if n.lower().endswith(".psd")]
                if psd:
                    print(f"    ★ 含 {len(psd)} 个 PSD: {psd[:3]}")
        else:
            fail += 1

    print(f"\n完成 ok={ok} fail={fail} -> {OUT}")


if __name__ == "__main__":
    main()