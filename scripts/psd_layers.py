#!/usr/bin/env python3
"""
psd_layers.py —— 对 KYC 核心 PSD 做图层分析：
  画布 / 图层总数 / 文字层数 / 智能对象数 / 文字层内容样本 / 字体

并行处理，每个文件独立超时。
"""
import json
import re
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path("./PSD")
TIMEOUT = 180

KYC_CATS = ["驾照", "护照", "签证", "SSN/社保", "军人证件", "银行卡", "学历/证书"]


def analyze(item):
    p = ROOT / item["folder"] / item["file"]
    if not p.exists():
        cand = list(ROOT.rglob(item["file"]))
        if not cand:
            return None
        p = cand[0]
    try:
        from psd_tools import PSDImage
        psd = PSDImage.open(p)
        layers = list(psd.descendants())
        texts = [l for l in layers if l.kind == "type"]
        smart = [l for l in layers if l.kind == "smartobject"]
        groups = [l for l in layers if l.kind == "group"]

        tinfo = []
        for t in texts[:12]:
            try:
                s = (t.text or "").replace("\r", " ").replace("\n", " ")[:44]
            except Exception:
                s = "?"
            tinfo.append({"name": (t.name or "")[:30], "text": s})

        fonts = set()
        for t in texts:
            try:
                f = (t.engine_dict or {}).get("StyleRun", {})
                fonts.add(str(t.resource_dict.get("FontSet") or "")[:0])
            except Exception:
                pass

        return dict(item, canvas=f"{psd.width}x{psd.height}",
                    layers=len(layers), texts=len(texts),
                    smarts=len(smart), groups=len(groups),
                    text_samples=tinfo, ok=True)
    except Exception as e:
        return dict(item, ok=False, err=f"{type(e).__name__}: {str(e)[:60]}")


def main():
    rows = json.loads(Path("psd_dedup.json").read_text(encoding="utf-8"))
    kyc = [r for r in rows if r["cat"] in KYC_CATS]
    print(f"分析 {len(kyc)} 个 KYC 核心 PSD…\n")

    out = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(analyze, r): r for r in kyc}
        done = 0
        for f in as_completed(futs):
            done += 1
            r = f.result()
            if r:
                out.append(r)
                if r.get("ok"):
                    print(f"  [{done:>2}] {r['file'][:48]:50s} {r['canvas']:>11s} "
                          f"图层{r['layers']:>4} 文字{r['texts']:>3} 智能{r['smarts']}")
                else:
                    print(f"  [{done:>2}] {r['file'][:48]:50s} ✗ {r.get('err','')[:40]}")

    Path("psd_layers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                      encoding="utf-8")

    ok = [x for x in out if x.get("ok")]
    withtext = [x for x in ok if x["texts"] > 0]
    print(f"\n成功解析 {len(ok)}/{len(out)}，其中有文字层的 {len(withtext)} 个")
    print(f"总文字层 {sum(x['texts'] for x in ok)} 个")
    print(f"总智能对象 {sum(x['smarts'] for x in ok)} 个")


if __name__ == "__main__":
    main()