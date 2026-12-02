#!/usr/bin/env python3
"""
build_manifest.py —— 生成 PSD 清单（含 sha256），供仓库记录与后续同步

仓库不直接存 PSD 本体（8GB 超过 GitHub 任何免费方案），
改为存清单 + 本地文件。需要恢复时用同目录的 sync_psd.py。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("./PSD")
OUT = Path("psd_manifest.json")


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
    rows = []
    total = 0
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        size = p.stat().st_size
        total += size
        rows.append({
            "path": rel,
            "size": size,
            "sha256": sha256(p),
        })
        print(f"  {rel[:70]:72s} {size/1048576:>7.1f}MB", flush=True)

    OUT.write_text(json.dumps({
        "count": len(rows),
        "total_bytes": total,
        "files": rows,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n共 {len(rows)} 个文件，{total/1073741824:.2f} GB")
    print(f"-> {OUT} ({OUT.stat().st_size/1048576:.1f} MB)")


if __name__ == "__main__":
    main()