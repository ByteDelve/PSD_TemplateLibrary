#!/usr/bin/env python3
"""
catalog_report.py —— 从 psd_catalog.json 生成：
  1. free_all.csv  —— 所有 $0 的 PSD 产品（可直接拿）
  2. paid_stats.md —— 付费产品的价格分布与站点对比
  3. 分类统计（证件 / 宠物 / 工牌 / 其他）
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

CAT = [
    ("宠物护照", r"cat |dog |animal|pet "),
    ("机构工牌", r"badge|church|law |attorney|police|fire|hospital|clinic|security|medical"),
    ("证件", r"passport|licen[cs]e|driving|visa|identity|id card|national id|residence|ssn"),
    ("账单", r"bank|statement|bill|invoice|utility"),
    ("学历", r"diploma|degree|certificate|bachelor|master|associate"),
]


def classify(name):
    for cat, pat in CAT:
        if re.search(pat, name, re.I):
            return cat
    return "其他"


def main():
    cat = json.loads(Path("psd_catalog.json").read_text(encoding="utf-8"))
    rows = []
    for host, items in cat.items():
        for x in items:
            rows.append({
                "store": host,
                "id": x["id"],
                "name": x["name"],
                "price": x["price"],
                "type": x["type"],
                "permalink": x.get("permalink", ""),
                "cat": classify(x["name"]),
                "_p": float(x["price"] or 0),
            })

    # 1. 免费清单
    free = [r for r in rows if r["_p"] == 0]
    with open("free_psd_all.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["store", "id", "name", "price", "type",
                                          "cat", "permalink"])
        w.writeheader()
        for r in sorted(free, key=lambda x: (x["store"], x["cat"], x["name"])):
            w.writerow({k: r[k] for k in w.fieldnames})

    # 2. 付费统计
    lines = ["# 全网 PSD 商品目录统计", "",
             f"共 **{len(rows)}** 个 PSD 商品，来自 **{len(cat)}** 个站点。", "",
             "## 按站点", "",
             "| 站点 | PSD 产品 | $0 | 最低价 | 最高价 | 均价 |",
             "|---|---:|---:|---:|---:|---:|"]
    for host, items in cat.items():
        if not items:
            continue
        prices = [float(x["price"] or 0) for x in items]
        paid = [p for p in prices if p > 0]
        free_n = sum(1 for p in prices if p == 0)
        lines.append(f"| {host} | {len(items)} | {free_n} | "
                     f"{min(paid) if paid else 0:.2f} | "
                     f"{max(paid) if paid else 0:.2f} | "
                     f"{sum(paid)/len(paid) if paid else 0:.2f} |")

    # 3. 分类
    lines += ["", "## 按类别（全部商品）", "",
              "| 类别 | 总数 | $0 | 付费 |", "|---|---:|---:|---:|"]
    bycat = defaultdict(lambda: {"n": 0, "free": 0})
    for r in rows:
        bycat[r["cat"]]["n"] += 1
        if r["_p"] == 0:
            bycat[r["cat"]]["free"] += 1
    for c, v in sorted(bycat.items(), key=lambda x: -x[1]["n"]):
        lines.append(f"| {c} | {v['n']} | {v['free']} | {v['n'] - v['free']} |")

    lines += ["", "## 免费 PSD 的分类分布", "",
              "| 类别 | 免费数量 |", "|---|---:|"]
    fc = Counter(r["cat"] for r in free)
    for c, n in fc.most_common():
        lines.append(f"| {c} | {n} |")

    Path("目录统计.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"总商品 {len(rows)}  免费 {len(free)}")
    print("\n免费分类：")
    for c, n in fc.most_common():
        print(f"  {c:8s} {n}")
    print("\n-> free_psd_all.csv / 目录统计.md")


if __name__ == "__main__":
    main()