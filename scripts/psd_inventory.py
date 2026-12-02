#!/usr/bin/env python3
"""
psd_inventory.py —— 全量盘点：每个 PSD 的尺寸 / 通道 / 位深 / 文件大小 / 分类

先只读 PSD 头（8BPS + 尺寸字段），速度快；
图层分析留给下一步（psd_inventory_layers.py）。
"""
import csv
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("./PSD")

CAT = [
    ("宠物护照", r"cat |dog |animal|pet "),
    ("驾照", r"licen|driv|\bdl\b|mass|maryland|hawaii|iowa|louisiana|manitoba|"
             r"connecticut|texas|\btx\b|new_york|ny_dl|california|alaska|"
             r"pennsylvania|virginia|ohio|florida|myanmar_driving|uae_dl"),
    ("护照", r"passport|pass_|\bpass\b"),
    ("签证", r"visa"),
    ("SSN/社保", r"ssn|social security"),
    ("军人证件", r"military|miltemp|djto"),
    ("银行卡", r"skrill|bank_card|debit|credit|mastercard|visa_card|moneycard|"
              r"chase|citi|walmart"),
    ("机构工牌", r"badge|church|law |lawyer|attorney|police|fire|hospital|clinic|"
                r"security|medical|doctor|chiropract|phlebotom|surgery|bible|"
                r"school|college|university|company|agency|pllc|real estate"),
    ("账单/发票", r"bill|statement|invoice|utilit|electric|energy|water|gas|"
                 r"comcast|payment stub|receipt"),
    ("学历/证书", r"diploma|degree|certificate|bachelor|master|associate|"
                 r"insurance|birth|divorce|marriage"),
    ("广告素材", r"^\d+x\d+|banner"),
]


def classify(name, folder):
    n = name + " " + folder
    for cat, pat in CAT:
        if re.search(pat, n, re.I):
            return cat
    return "其他"


def read_header(p):
    try:
        with open(p, "rb") as f:
            b = f.read(26)
        if len(b) < 26 or b[:4] != b"8BPS":
            return None
        ver = struct.unpack(">H", b[4:6])[0]
        ch = struct.unpack(">H", b[12:14])[0]
        h, w = struct.unpack(">II", b[14:22])
        depth = struct.unpack(">H", b[22:24])[0]
        return {"version": ver, "w": w, "h": h, "channels": ch, "depth": depth}
    except Exception:
        return None


def main():
    rows = []
    for p in ROOT.rglob("*.psd"):
        hdr = read_header(p)
        rel = p.relative_to(ROOT)
        folder = rel.parts[0] if len(rel.parts) > 1 else ""
        rec = {
            "file": p.name,
            "folder": folder,
            "mb": round(p.stat().st_size / 1048576, 2),
            "cat": classify(p.name, folder),
        }
        if hdr:
            rec.update(hdr)
            rec["megapixel"] = round(hdr["w"] * hdr["h"] / 1e6, 2)
        else:
            rec.update({"version": 0, "w": 0, "h": 0, "channels": 0, "depth": 0,
                        "megapixel": 0})
        rows.append(rec)

    rows.sort(key=lambda x: (x["cat"], -x["mb"]))
    with open("PSD清单.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["cat", "folder", "file", "mb",
                                          "w", "h", "megapixel", "channels",
                                          "depth", "version"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})

    # 按类别汇总
    bycat = defaultdict(lambda: {"n": 0, "mb": 0.0})
    for r in rows:
        bycat[r["cat"]]["n"] += 1
        bycat[r["cat"]]["mb"] += r["mb"]

    print(f"PSD 总数 {len(rows)}  "
          f"{sum(r['mb'] for r in rows):.0f} MB\n")
    print(f"{'类别':<12}{'数量':>6}{'大小(MB)':>12}")
    print("-" * 32)
    for c, v in sorted(bycat.items(), key=lambda x: -x[1]["n"]):
        print(f"{c:<12}{v['n']:>6}{v['mb']:>12.0f}")

    # 按分辨率分布
    print("\n分辨率分布（Top 12）:")
    res = Counter(f"{r['w']}x{r['h']}" for r in rows if r["w"])
    for k, n in res.most_common(12):
        print(f"  {k:<14}{n:>4} 个")

    hi = [r for r in rows if r["megapixel"] >= 2.0]
    print(f"\n≥200 万像素（高清）: {len(hi)} 个")

    Path("psd_inventory.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    print("\n-> PSD清单.csv / psd_inventory.json")


if __name__ == "__main__":
    main()