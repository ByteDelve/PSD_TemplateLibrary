#!/usr/bin/env python3
"""free_dedup.py —— 免费证件类去重，输出可执行的下载清单"""
import json
import re
from collections import defaultdict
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


def norm(name):
    """归一化产品名用于跨站去重"""
    s = name.lower()
    s = re.sub(r"\bfree\b|\bdownload\b|\btemplate\b|\bformat\b|\bfully\b|\beditable\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"\s+", " ", s)


def main():
    cat = json.loads(Path("psd_catalog.json").read_text(encoding="utf-8"))
    bykey = defaultdict(list)
    for host, items in cat.items():
        for x in items:
            if float(x["price"] or 0) != 0:
                continue
            k = norm(x["name"])
            bykey[k].append({"store": host, "id": x["id"], "name": x["name"],
                             "type": x["type"],
                             "variations": x.get("variations") or [],
                             "cat": classify(x["name"]),
                             "permalink": x.get("permalink", "")})

    print(f"免费 PSD 产品：{sum(len(v) for v in bykey.values())} 条，去重后 {len(bykey)} 个")

    # 按类别统计去重后
    cats = defaultdict(int)
    for k, v in bykey.items():
        cats[v[0]["cat"]] += 1
    print("\n去重后分类：")
    for c, n in sorted(cats.items(), key=lambda x: -x[1]):
        print(f"  {c:8s} {n}")

    # 证件类清单
    cert = {k: v for k, v in bykey.items() if v[0]["cat"] == "证件"}
    print(f"\n=== 免费证件 PSD（去重 {len(cert)} 个）")
    for k in sorted(cert):
        v = cert[k]
        stores = ",".join(sorted({x["store"] for x in v}))
        print(f"  {v[0]['name'][:62]:64s} [{stores}]")

    # 写出可执行清单
    out = []
    for k, v in bykey.items():
        out.append({"key": k, "cat": v[0]["cat"], "name": v[0]["name"],
                    "stores": [{"store": x["store"], "id": x["id"],
                                "type": x["type"],
                                "variations": x["variations"]} for x in v]})
    Path("free_dedup.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    print(f"\n-> free_dedup.json（{len(out)} 个唯一产品）")


if __name__ == "__main__":
    main()