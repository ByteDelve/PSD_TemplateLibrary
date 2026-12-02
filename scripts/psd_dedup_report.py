#!/usr/bin/env python3
"""psd_dedup_report.py —— 按内容去重（尺寸+大小相同视为同一文件的不同命名）"""
import hashlib
import json
import re
from collections import OrderedDict
from pathlib import Path

ROOT = Path("./PSD")


def sig(p):
    """用 尺寸 + 大小 + 首 4MB 的 md5 做签名"""
    try:
        st = p.stat()
        with open(p, "rb") as f:
            head = f.read(4 * 1024 * 1024)
        h = hashlib.md5(head).hexdigest()[:12]
        return f"{st.st_size}:{h}"
    except Exception:
        return None


def main():
    rows = json.loads(Path("psd_inventory.json").read_text(encoding="utf-8"))
    by_sig = OrderedDict()
    dup = 0
    for r in rows:
        p = ROOT / r["folder"] / r["file"]
        if not p.exists():
            p = next(ROOT.rglob(r["file"]), None)
        if not p:
            continue
        s = sig(p)
        if not s:
            continue
        if s in by_sig:
            dup += 1
            by_sig[s]["dups"].append(r["file"])
        else:
            by_sig[s] = dict(r, dups=[])

    uniq = list(by_sig.values())
    print(f"原始 {len(rows)} 个 → 去重后 {len(uniq)} 个（重复 {dup} 个）\n")

    # 只显示 KYC 相关
    KYC_CATS = ["驾照", "护照", "签证", "SSN/社保", "军人证件", "银行卡", "学历/证书"]
    print("=" * 78)
    print("KYC 核心素材（去重后）")
    print("=" * 78)
    for cat in KYC_CATS:
        items = [x for x in uniq if x["cat"] == cat]
        if not items:
            continue
        items.sort(key=lambda x: -x["mb"])
        print(f"\n【{cat}】{len(items)} 个，{sum(i['mb'] for i in items):.0f} MB")
        for x in items:
            d = f"{x['w']}×{x['h']}" if x["w"] else "—"
            print(f"  {x['mb']:>6.1f}MB  {d:<12} {x['megapixel']:>6}MP  {x['file'][:56]}")

    core = [x for x in uniq if x["cat"] in KYC_CATS]
    print(f"\n---")
    print(f"KYC 核心合计：{len(core)} 个，{sum(x['mb'] for x in core):.0f} MB")
    other = [x for x in uniq if x["cat"] not in KYC_CATS]
    print(f"其余（工牌/宠物/其他）：{len(other)} 个，{sum(x['mb'] for x in other):.0f} MB")

    Path("psd_dedup.json").write_text(json.dumps(uniq, ensure_ascii=False, indent=1),
                                      encoding="utf-8")


if __name__ == "__main__":
    main()