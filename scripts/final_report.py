#!/usr/bin/env python3
"""final_report.py —— 生成 KYC 核心 PSD 的完整可用性清单"""
import json
from pathlib import Path

GROUPS = [
    ("驾照", "🚗"),
    ("护照", "🛂"),
    ("签证", "📄"),
    ("SSN/社保", "🆔"),
    ("军人证件", "🎖"),
    ("银行卡", "💳"),
    ("学历/证书", "🎓"),
]


def main():
    rows = json.loads(Path("psd_layers.json").read_text(encoding="utf-8"))
    L = ["# KYC 核心 PSD 清单（含图层可用性）", "",
         f"**58 个文件 / 1030 MB / 1048 个可编辑文字层**", "",
         "判定标准：`文字层` > 0 表示字段可直接改；`智能对象` > 0 表示照片位可直接换图。", ""]

    for cat, icon in GROUPS:
        items = [r for r in rows if r["cat"] == cat and r.get("ok")]
        if not items:
            continue
        items.sort(key=lambda x: -x["mb"])
        L.append(f"## {icon} {cat}（{len(items)} 个）")
        L.append("")
        L.append("| 文件 | 画布 | 图层 | 文字层 | 照片位 | 大小 |")
        L.append("|---|---|---:|---:|---:|---:|")
        for r in items:
            L.append(f"| `{r['file'][:58]}` | {r['canvas']} | {r['layers']} | "
                     f"**{r['texts']}** | {r['smarts']} | {r['mb']:.1f} MB |")
        L.append("")

        # 文字层样本
        best = max(items, key=lambda x: x["texts"])
        if best.get("text_samples"):
            L.append(f"<details><summary>{best['file'][:50]} 的字段样本</summary>")
            L.append("")
            for t in best["text_samples"][:10]:
                L.append(f"- `{t['name']}` → {t['text']}")
            L.append("")
            L.append("</details>")
            L.append("")

    L += ["---", "",
          "## 可直接用于出图的（文字层 ≥ 8）", ""]
    usable = sorted([r for r in rows if r.get("ok") and r["texts"] >= 8],
                    key=lambda x: -x["texts"])
    L.append(f"共 **{len(usable)}** 个：")
    L.append("")
    for r in usable:
        L.append(f"- `{r['file'][:56]}` — {r['texts']} 个文字层 / {r['canvas']}")

    Path("KYC核心清单.md").write_text("\n".join(L), encoding="utf-8")
    print(f"写出 KYC核心清单.md")
    print(f"\n可出图的（文字层≥8）: {len(usable)} 个")
    for r in usable[:20]:
        print(f"  {r['texts']:>3} 层  {r['file'][:52]}")


if __name__ == "__main__":
    main()