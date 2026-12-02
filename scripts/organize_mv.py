#!/usr/bin/env python3
"""organize_mv.py —— 把 mv_all 按用途重排"""
import re
import shutil
from pathlib import Path

SRC = Path("./mv_all")
DST = Path("./mv_docs")

RULES = [
    ("预订确认单", r"Airbnb|Confirmation|hotel|booking|reservation"),
    ("银行账单", r"bank|statement"),
    ("水电账单", r"bill|utility|electric|water|gas|energy"),
    ("证件类", r"divorce|certificate|licen|passport|ssn|id_|identity"),
    ("发票工资单", r"invoice|paystub|pay_stub|payslip|receipt"),
    ("字体", r"\.(ttf|otf|ttc)$"),
    ("图片素材", r"\.(jpg|jpeg|png|gif|webp)$"),
]


def main():
    DST.mkdir(exist_ok=True)
    for name, _ in RULES:
        (DST / name).mkdir(exist_ok=True)
    (DST / "其他").mkdir(exist_ok=True)

    moved = {}
    for f in SRC.rglob("*"):
        if not f.is_file():
            continue
        if f.suffix.lower() not in (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
                                    ".jpg", ".jpeg", ".png", ".gif", ".webp",
                                    ".ttf", ".otf", ".ttc", ".rtf"):
            continue
        target = None
        for name, pat in RULES:
            if re.search(pat, f.name, re.I):
                target = name
                break
        if target is None:
            target = "其他"
        dst = DST / target / f.name
        if dst.exists():
            dst = DST / target / (f.stem + "_" + str(abs(hash(str(f))) % 9973) + f.suffix)
        shutil.move(str(f), str(dst))
        moved[target] = moved.get(target, 0) + 1

    total = 0
    for d in sorted(DST.iterdir()):
        if not d.is_dir():
            continue
        n = len(list(d.glob("*")))
        sz = sum(x.stat().st_size for x in d.glob("*") if x.is_file())
        total += n
        print(f"  {d.name:12s} {n:>5} 个  {sz / 1048576:>7.0f} MB")
    print(f"\n合计 {total} 个文件 -> {DST}")


if __name__ == "__main__":
    main()