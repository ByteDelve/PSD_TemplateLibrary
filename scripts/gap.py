import json
import re
from collections import defaultdict
from pathlib import Path

# 已有 PSD
inv = json.loads(Path("psd_inventory.json").read_text(encoding="utf-8"))

COUNTRY = {
    "alabama": "美国", "alaska": "美国", "arizona": "美国", "arkansas": "美国",
    "california": "美国", "colorado": "美国", "connecticut": "美国",
    "delaware": "美国", "florida": "美国", "georgia": "美国", "hawaii": "美国",
    "idaho": "美国", "illinois": "美国", "indiana": "美国", "iowa": "美国",
    "kansas": "美国", "kentucky": "美国", "louisiana": "美国", "maine": "美国",
    "maryland": "美国", "massachusetts": "美国", "michigan": "美国",
    "minnesota": "美国", "mississippi": "美国", "missouri": "美国",
    "montana": "美国", "nebraska": "美国", "nevada": "美国",
    "new hampshire": "美国", "new jersey": "美国", "new mexico": "美国",
    "new york": "美国", "north carolina": "美国", "north dakota": "美国",
    "ohio": "美国", "oklahoma": "美国", "oregon": "美国", "pennsylvania": "美国",
    "rhode island": "美国", "south carolina": "美国", "south dakota": "美国",
    "tennessee": "美国", "texas": "美国", "utah": "美国", "vermont": "美国",
    "virginia": "美国", "washington": "美国", "west virginia": "美国",
    "wisconsin": "美国", "wyoming": "美国",
    "manitoba": "加拿大", "ontario": "加拿大", "quebec": "加拿大",
    "british columbia": "加拿大",
    "australia": "澳大利亚", "new south wales": "澳大利亚",
    "queensland": "澳大利亚", "victoria": "澳大利亚",
    "western australia": "澳大利亚",
}

DOC = [("护照", r"passport"), ("驾照", r"driver licen|driving licen"),
       ("ID卡", r"id card"), ("签证", r"visa"), ("SSN", r"ssn"),
       ("银行", r"bank"), ("出生", r"birth"), ("水电", r"utilit")]


def doc_of(name):
    n = name.lower()
    for k, pat in DOC:
        if re.search(pat, n):
            return k
    return "其他"


def country_of(name):
    n = name.lower()
    for k, v in COUNTRY.items():
        if k in n:
            return f"{v}({k})"
    # 直接用首词
    return name.split()[0] if name.split() else "?"


# 已有：按 国家+类型 建索引
have = set()
for r in inv:
    if r["cat"] not in ("驾照", "护照", "签证", "SSN/社保"):
        continue
    f = r["file"].lower()
    have.add((country_of(f), doc_of(f)))

cat = json.loads(Path("allpsd_catalog.json").read_text(encoding="utf-8"))
need = defaultdict(list)
for x in cat:
    k = (country_of(x["name"]), doc_of(x["name"]))
    need[k].append(x)

missing = []
for k, items in need.items():
    if k not in have:
        price = min(float(i["price"]) / 100 for i in items)
        missing.append((k, len(items), price, items[0]["name"][:52]))

lines = ["# 证件缺口对照表", "",
         f"已有 KYC 证件组合 **{len(have)}** 种，allpsdtemplates 提供 **{len(need)}** 种组合。", ""]

for k in have:
    pass

print(f"已有组合 {len(have)}："
      + ", ".join(f"{c}/{d}" for c, d in sorted(have)))

print(f"\nallpsdtemplates 组合 {len(need)}")

missing.sort(key=lambda x: (x[0][1], x[0][0]))
print(f"\n=== 你还没有的（{len(missing)} 种）")
cur = None
total = 0.0
for (c, d), n, p, sample in missing:
    if d != cur:
        print(f"\n【{d}】")
        cur = d
    print(f"  {c:<34} {n} 个  最低 ${p:.0f}   {sample}")
    total += p
print(f"\n按每组合各买 1 个计算，补齐约 ${total:.0f}")

Path("缺口对照.md").write_text("\n".join(lines + [
    "| 国家 | 类型 | 该组合数量 | 最低价 | 样例 |",
    "|---|---|---:|---:|---|",
] + [f"| {c} | {d} | {n} | ${p:.0f} | {s} |"
     for (c, d), n, p, s in missing]), encoding="utf-8")