#!/usr/bin/env python3
"""
psd_background.py —— 为可用模板生成「无文字层」的干净底图

做法：把 PSD 里所有 type 图层设为不可见，再 composite，
      得到只有底纹/图案/照片框的底图，供 canvas 在上面重绘文字。

只处理文字层 ≥ 6 的文件，避免浪费时间。
超大画布（>40MP）自动降采样到 3000px 长边，防止内存爆。
"""
import json
import sys
from pathlib import Path

ROOT = Path("./PSD")
OUT = Path("./psd_bg")
MAXPIX = 3000


def main():
    idx = json.loads(Path("psd_index_full.json").read_text(encoding="utf-8"))
    targets = [r for r in idx if r.get("ok") and r.get("text_count", 0) >= 6]
    print(f"待生成底图 {len(targets)} 个\n")
    OUT.mkdir(exist_ok=True)

    from psd_tools import PSDImage
    ok = fail = 0
    for i, r in enumerate(targets, 1):
        p = ROOT / r["folder"] / r["file"]
        if not p.exists():
            c = list(ROOT.rglob(r["file"]))
            if not c:
                fail += 1; continue
            p = c[0]
        dest = OUT / (Path(r["file"]).stem[:90] + ".png")
        if dest.exists() and dest.stat().st_size > 5000:
            ok += 1
            continue
        try:
            psd = PSDImage.open(p)
            for l in psd.descendants():
                if l.kind == "type":
                    l.visible = False
            comp = psd.composite()
            if comp is None:
                fail += 1
                print(f"  {i:>3} ✗ 无合成 {r['file'][:44]}")
                continue
            w, h = comp.size
            if max(w, h) > MAXPIX:
                s = MAXPIX / max(w, h)
                comp = comp.resize((max(1, int(w * s)), max(1, int(h * s))))
            comp = comp.convert("RGB")
            comp.save(dest, "PNG", optimize=True)
            ok += 1
            print(f"  {i:>3} ✓ {comp.size[0]}x{comp.size[1]}  {r['file'][:44]}")
        except Exception as e:
            fail += 1
            print(f"  {i:>3} ✗ {type(e).__name__} {r['file'][:40]}")

    print(f"\n完成 ok={ok} fail={fail} -> {OUT}")


if __name__ == "__main__":
    main()