#!/usr/bin/env python3
"""
sync_psd.py —— 按 psd_manifest.json 校验本地 PSD，并报告缺失/损坏

仓库里不存 PSD 本体（8GB 超 GitHub 限制），只存清单。
换机器或需要恢复时：
  1. 把 PSD 目录放回仓库根（或改 --root 指定路径）
  2. 跑本脚本，它会按 sha256 校验
  3. 缺失的文件会列出来，按 SOURCES.md 的记录去对应站点重新采集

用法：
  python sync_psd.py             # 校验
  python sync_psd.py --list      # 只列清单
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "psd_manifest.json"


def sha256(p, chunk=4 * 1024 * 1024):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT / "PSD"))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--quick", action="store_true", help="只比大小，不校验哈希")
    args = ap.parse_args()

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    base = Path(args.root)

    if args.list:
        for f in data["files"]:
            print(f"{f['size']/1048576:>8.1f}MB  {f['path']}")
        print(f"\n共 {data['count']} 个，{data['total_bytes']/1073741824:.2f} GB")
        return

    missing, bad, ok = [], [], 0
    for f in data["files"]:
        p = base / f["path"]
        if not p.exists():
            missing.append(f["path"])
            continue
        if p.stat().st_size != f["size"]:
            bad.append((f["path"], "size"))
            continue
        if args.quick:
            ok += 1
            continue
        if sha256(p) != f["sha256"]:
            bad.append((f["path"], "hash"))
            continue
        ok += 1

    total = data["count"]
    print(f"清单 {total} 个文件，{data['total_bytes']/1073741824:.2f} GB")
    print(f"  完整   {ok}")
    print(f"  缺失   {len(missing)}")
    print(f"  不一致 {len(bad)}")

    if missing:
        print("\n缺失文件：")
        for m in missing[:40]:
            print("  -", m)
        if len(missing) > 40:
            print(f"  ... 还有 {len(missing)-40} 个")
    if bad:
        print("\n大小/哈希不一致：")
        for m, why in bad[:20]:
            print(f"  - [{why}] {m}")

    sys.exit(0 if not missing and not bad else 1)


if __name__ == "__main__":
    main()