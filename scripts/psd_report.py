#!/usr/bin/env python3
"""psd_report.py —— 检查 PSD 图层结构，导出预览图"""
import sys
from pathlib import Path

from psd_tools import PSDImage


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "./psd_pool")
    outdir = Path("./psd_preview")
    outdir.mkdir(exist_ok=True)

    seen = set()
    for p in sorted(root.rglob("*.psd")):
        key = (p.name, p.stat().st_size)
        if key in seen:
            continue
        seen.add(key)
        print(f"\n{'=' * 70}\n{p.name}  {p.stat().st_size // 1024}KB")
        try:
            psd = PSDImage.open(p)
        except Exception as e:
            print("  打开失败:", type(e).__name__, str(e)[:80])
            continue
        print(f"  画布 {psd.width}x{psd.height}  模式={psd.color_mode}")

        layers = list(psd.descendants())
        texts = [l for l in layers if l.kind == "type"]
        print(f"  图层 {len(layers)} 个，其中文字层 {len(texts)} 个")

        print("  顶层结构：")
        for l in list(psd)[:12]:
            print(f"    [{l.kind:10s}] {l.name[:50]}  visible={l.visible}")

        if texts:
            print("  文字层（可编辑字段）：")
            for l in texts[:20]:
                try:
                    txt = l.text.replace("\r", " ")[:60]
                except Exception:
                    txt = "?"
                print(f"    \"{l.name[:22]:24s}\" = {txt}")

        try:
            comp = psd.composite()
            if comp:
                out = outdir / (p.stem[:40] + ".png")
                comp.save(out)
                print(f"  预览 -> {out}")
        except Exception as e:
            print("  合成失败:", type(e).__name__, str(e)[:70])


if __name__ == "__main__":
    main()