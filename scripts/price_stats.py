import json
from collections import defaultdict

d = json.load(open("allpsd_catalog.json"))


def cat(n):
    n = n.lower()
    for k in ["passport", "driver license", "id card", "bank", "birth",
              "utility", "visa", "ssn"]:
        if k in n:
            return k
    return "other"


agg = defaultdict(list)
for x in d:
    agg[cat(x["name"])].append(float(x["price"]) / 100)

print(f"{'类别':<16}{'数量':>6}{'单价档':>22}{'全买小计':>10}")
print("-" * 56)
total = 0
for k, v in sorted(agg.items(), key=lambda x: -len(x[1])):
    p = sorted(set(v))
    cost = sum(v)
    total += cost
    print(f"{k:<16}{len(v):>6}{str(p):>22}{cost:>10.0f}")

print("-" * 56)
print(f"全部买下约 ${total:.0f}")

# 只看护照和驾照
core = [x for x in d if cat(x["name"]) in ("passport", "driver license")]
core_total = sum(float(x["price"]) / 100 for x in core)
print(f"\n护照+驾照 {len(core)} 个，全买 ${core_total:.0f}")