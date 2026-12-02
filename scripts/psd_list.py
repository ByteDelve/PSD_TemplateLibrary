#!/usr/bin/env python3
"""psd_list.py —— 按类别输出可读清单"""
import json
from pathlib import Path

IMPORTANT = ["驾照", "护照", "签证", "SSN/社保", "军人证件", "银行卡", "学历/证书",
             "账单/发票", "其他"]


def main():
    rows = json.loads(Path("psd_inventory.json").read_text(encoding="utf-8"))
    lines = ["# PSD 素材清单", "",
             f"共 **{len(rows)}** 个 PSD，{sum(r['mb'] for r in rows):.0f} MB", ""]

    for cat in IMPORTANT:
        items = [r for r in rows if r["cat"] == cat]
        if not items:
            continue
        items.sort(key=lambda x: -x["mb"])
        lines.append(f"## {cat}（{len(items)} 个，{sum(r['mb'] for r in items):.0f} MB）")
        lines.append("")
        lines.append("| 文件 | 尺寸 | 像素 | 大小 |")
        lines.append("|---|---|---|---:|")
        for r in items:
            dim = f"{r['w']}×{r['h']}" if r["w"] else "—"
            lines.append(f"| `{r['file'][:70]}` | {dim} | "
                         f"{r['megapixel']}MP | {r['mb']} MB |")
        lines.append("")

    # 摘要
    lines += ["## 全部类别", "", "| 类别 | 数量 | 大小 |", "|---|---:|---:|"]
    from collections import defaultdict
    agg = defaultdict(lambda: [0, 0.0])
    for r in rows:
        agg[r["cat"]][0] += 1
        agg[r["cat"]][1] += r["mb"]
    for c, v in sorted(agg.items(), key=lambda x: -x[1][0]):
        lines.append(f"| {c} | {v[0]} | {v[1]:.0f} MB |")

    Path("PSD清单.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"写出 PSD清单.md（{len(rows)} 行）")

    # 控制台摘要：只打重要的
    for cat in IMPORTANT[:7]:
        items = [r for r in rows if r["cat"] == cat]
        if items:
            print(f"\n=== {cat}（{len(items)}）")
            for r in sorted(items, key=lambda x: -x["mb"])[:12]:
                print(f"  {r['mb']:>6.1f}MB  {r['w']}x{r['h']:<10} {r['file'][:52]}")


if __name__ == "__main__":
    main()