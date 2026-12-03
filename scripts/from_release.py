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
import time
import zipfile
from pathlib import Path

import curl_cffi

OWNER = "ByteDelve"
REPO = "PSD_TemplateLibrary"
TAG = "psd-v1"

ROOT = Path(__file__).resolve().parent.parent
PSD = ROOT / "PSD"
DL = ROOT / ".download"

# 分卷前缀 → 解压目标目录
DEST = {
    "certificates": PSD,
    "pet-passport": PSD,
    "badges": PSD,
    "other": PSD,
    "mv-docs": ROOT / "mv_docs",
    "kyc-assets": ROOT / "kyc",
    "fonts": ROOT / "fonts",
}


def dest_for(name):
    for prefix, d in DEST.items():
        if name.startswith(prefix):
            return d
    return PSD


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


CHUNK = 1024 * 1024        # 默认 1MB 一块，失败只重试该块
MAX_RETRY = 15             # 每块最多重试次数
TIMEOUT = 90


def download(asset, chunk=None, retry=None):
    """分块 Range 下载：每块独立请求，失败只重试该块

    为什么分块：GitHub 的 release CDN 在部分网络下会重置长连接，
    整包下载几乎必失败。切成小块后每块都能独立重试，慢但一定能完成。
    """
    name, size, url = asset["name"], asset["size"], asset["url"]
    step = chunk or CHUNK
    tries = retry or MAX_RETRY

    dest = DL / name
    if dest.exists() and dest.stat().st_size == size:
        print(f"  ✓ {name:30s} 已存在", flush=True)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = DL / (name + ".part")

    pos = part.stat().st_size if part.exists() else 0
    if pos > size:
        part.unlink()
        pos = 0

    t0 = time.time()
    with open(part, "ab") as f:
        while pos < size:
            end = min(pos + step - 1, size - 1)
            got = None
            for _ in range(tries):
                try:
                    s = curl_cffi.Session(impersonate="chrome")
                    r = s.get(url, timeout=TIMEOUT,
                              headers={"Range": f"bytes={pos}-{end}"})
                    if r.status_code == 206 and len(r.content) == end - pos + 1:
                        got = r.content
                        break
                    if r.status_code == 200:
                        got = r.content          # 服务端不支持 Range
                        break
                except Exception:
                    time.sleep(1)
            if got is None:
                raise RuntimeError(f"卡在 {pos}/{size}，该块重试 {tries} 次均失败")

            f.write(got)
            pos += len(got)
            f.flush()

            el = time.time() - t0
            sp = pos / el / 1048576 if el else 0
            print(f"\r  ↓ {name:26s} {pos/size*100:5.1f}% "
                  f"{pos/1048576:.0f}/{size/1048576:.0f} MB  {sp:.2f} MB/s",
                  end="", flush=True)

    print(flush=True)
    if part.stat().st_size != size:
        raise RuntimeError(f"不完整 {part.stat().st_size}/{size}")
    part.rename(dest)
    return dest


def sha256_file(p, chunk=4 * 1024 * 1024):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def verify_zip(p, expect):
    """比对 GitHub 提供的内容 digest"""
    if not expect:
        return True, "无 digest"
    got = sha256_file(p)
    if got == expect:
        return True, got[:16]
    return False, f"期望 {expect[:16]} 实得 {got[:16]}"


def unzip(p, target=None):
    target = target or PSD
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        bad = z.testzip()
        if bad:
            raise RuntimeError(f"压缩包损坏: {bad}")
        z.extractall(target)
    return len(names)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只下载名字含该串的分卷")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--keep", action="store_true", help="保留压缩包")
    ap.add_argument("--chunk", type=int, default=0,
                    help="分块大小(字节)，网络差时调小，默认 1MB")
    ap.add_argument("--retry", type=int, default=0,
                    help="每块重试次数，默认 15")
    ap.add_argument("--force", action="store_true",
                    help="sha256 不匹配时仍然解压")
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
            p = download(a, chunk=args.chunk or None,
                         retry=args.retry or None)
            ok, info = verify_zip(p, a.get("sha256"))
            if ok:
                print(f"  ✓ sha256 {info}", flush=True)
            else:
                print(f"  ✗ sha256 校验失败 {info}", flush=True)
                if not args.force:
                    raise RuntimeError("校验失败，已跳过解压")
            n = unzip(p, dest_for(a["name"]))
            print(f"  ✓ 解压 {n} 个文件到 {dest_for(a['name']).name}/", flush=True)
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