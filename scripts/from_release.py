#!/usr/bin/env python3
"""
from_release.py —— 从 GitHub Releases 下载并还原全部 PSD

用法：
  python scripts/from_release.py                # 全部下载
  python scripts/from_release.py --only certificates   # 只要证件类
  python scripts/from_release.py --list         # 只看清单
  python scripts/from_release.py --check        # 只校验已有文件

下载后自动解压到 PSD/，目录结构与源一致，再跑 sync_psd.py 校验 sha256。
"""
import argparse
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

import curl_cffi

OWNER = "ByteDelve"
REPO = "PSD_TemplateLibrary"
TAG = "psd-v1"

ROOT = Path(__file__).resolve().parent.parent
PSD = ROOT / "PSD"
DL = ROOT / ".download"


def api(path):
    s = curl_cffi.Session(impersonate="chrome")
    s.headers.update({"Accept": "application/vnd.github+json",
                      "User-Agent": "psd-download"})
    tok = os.environ.get("GH_TOKEN", "").strip()
    if tok:
        s.headers["Authorization"] = "Bearer " + tok
    return s, s.get("https://api.github.com" + path, timeout=60)


def fetch_assets():
    cached = ROOT / "psd_release_manifest.json"
    if cached.exists():
        try:
            j = json.loads(cached.read_text(encoding="utf-8"))
            if j.get("volumes"):
                return j["volumes"]
        except Exception:
            pass
    s, r = api(f"/repos/{OWNER}/{REPO}/releases/tags/{TAG}")
    if r.status_code != 200:
        sys.exit(f"release 读取失败: {r.status_code}")
    return [{"name": a["name"], "size": a["size"],
             "url": a["browser_download_url"]}
            for a in r.json().get("assets", [])]


def download(asset):
    name, size, url = asset["name"], asset["size"], asset["url"]
    dest = DL / name
    if dest.exists() and dest.stat().st_size == size:
        print(f"  ✓ {name:30s} 已存在", flush=True)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    s = curl_cffi.Session(impersonate="chrome")
    done = 0
    with s.stream("GET", url, timeout=3600) as r:
        total = int(r.headers.get("content-length") or size)
        with open(part, "wb") as f:
            for chunk in r.iter_content(1024 * 512):
                if not chunk:
                    continue
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = done / total * 100
                    print(f"\r  ↓ {name:30s} {pct:5.1f}% "
                          f"{done/1048576:.0f}/{total/1048576:.0f} MB",
                          end="", flush=True)
    print(flush=True)
    part.rename(dest)
    return dest


def unzip(p):
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        z.extractall(PSD)
    return len(names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只下载名字含该串的分卷")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--keep", action="store_true", help="保留压缩包")
    args = ap.parse_args()

    assets = fetch_assets()
    if args.only:
        assets = [a for a in assets if args.only in a["name"]]

    total = sum(a["size"] for a in assets)
    print(f"分卷 {len(assets)} 个，合计 {total/1073741824:.2f} GB\n")

    if args.list:
        for a in assets:
            print(f"  {a['name']:32s} {a['size']/1048576:>8.1f} MB")
        return

    if args.check:
        ok = sum(1 for a in assets
                 if (DL / a["name"]).exists()
                 and (DL / a["name"]).stat().st_size == a["size"])
        print(f"已下载 {ok}/{len(assets)}")
        have = len(list(PSD.rglob("*.psd"))) if PSD.exists() else 0
        print(f"PSD/ 现有 {have} 个文件")
        return

    DL.mkdir(exist_ok=True)
    PSD.mkdir(exist_ok=True)

    for i, a in enumerate(assets, 1):
        print(f"\n[{i}/{len(assets)}] {a['name']}")
        try:
            p = download(a)
            n = unzip(p)
            print(f"  ✓ 解压 {n} 个文件到 PSD/", flush=True)
            if not args.keep:
                p.unlink()
        except Exception as e:
            print(f"  ✗ {type(e).__name__}: {str(e)[:100]}", flush=True)

    have = len(list(PSD.rglob("*.psd")))
    size = sum(p.stat().st_size for p in PSD.rglob("*.psd"))
    print(f"\n完成：PSD/ 共 {have} 个文件，{size/1073741824:.2f} GB")
    print("校验完整性：python scripts/sync_psd.py")


if __name__ == "__main__":
    main()