#!/usr/bin/env python3
"""country_index.py —— 把预订确认单按国家/类型整理成清单"""
import json
import re
from collections import defaultdict
from pathlib import Path

SRC = Path("./mv_docs/预订确认单")
OUT = Path("./mv_docs/_索引")


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for f in SRC.iterdir():
        if not f.is_file():
            continue
        stem = f.stem
        ext = f.suffix.lower()
        # 国家 + 类型：<Country>_<Type>
        m = re.match(r"^(.*?)_(\w+)$", stem)
        if m:
            country, kind = m.group(1), m.group(2)
        else:
            country, kind = stem, "Unknown"
        country = country.replace("_", " ").strip()
        rows.append({"country": country, "kind": kind, "ext": ext,
                     "file": f.name, "kb": round(f.stat().st_size / 1024)})

    by_country = defaultdict(lambda: {"Airbnb": [], "Confirmation": [], "other": []})
    for r in rows:
        k = r["kind"]
        key = "Airbnb" if "airbnb" in k.lower() else (
            "Confirmation" if "confirm" in k.lower() else "other")
        by_country[r["country"]][key].append(r)

    # 写 JSON
    (OUT / "by_country.json").write_text(
        json.dumps({c: {k: [x["file"] for x in v] for k, v in d.items()}
                    for c, d in by_country.items()},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    # 写 Markdown 表
    lines = ["# 预订确认单 · 国家索引", "",
             f"共 **{len(rows)}** 个文件，覆盖 **{len(by_country)}** 个国家/地区。", "",
             "| 国家/地区 | Airbnb | Confirmation | 其他 | PDF | DOC | 合计 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for c in sorted(by_country, key=lambda x: x.lower()):
        d = by_country[c]
        files = d["Airbnb"] + d["Confirmation"] + d["other"]
        n_pdf = sum(1 for x in files if x["ext"] == ".pdf")
        n_doc = sum(1 for x in files if x["ext"] in (".doc", ".docx"))
        lines.append(f"| {c} | {len(d['Airbnb'])} | {len(d['Confirmation'])} | "
                     f"{len(d['other'])} | {n_pdf} | {n_doc} | {len(files)} |")

    # 只有 Airbnb / 只有 Confirmation / 两者都有
    only_a = [c for c, d in by_country.items() if d["Airbnb"] and not d["Confirmation"]]
    only_c = [c for c, d in by_country.items() if d["Confirmation"] and not d["Airbnb"]]
    both = [c for c, d in by_country.items() if d["Airbnb"] and d["Confirmation"]]
    lines += ["", "## 覆盖情况", "",
              f"- **两种都有**（{len(both)}）：{', '.join(sorted(both))}",
              f"- **仅 Airbnb**（{len(only_a)}）：{', '.join(sorted(only_a))}",
              f"- **仅 Confirmation**（{len(only_c)}）：{', '.join(sorted(only_c))}"]

    (OUT / "国家索引.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"文件 {len(rows)}，国家 {len(by_country)}")
    print(f"  两种都有 {len(both)}，仅 Airbnb {len(only_a)}，仅 Confirmation {len(only_c)}")
    print(f"-> {OUT / '国家索引.md'}")


if __name__ == "__main__":
    main()