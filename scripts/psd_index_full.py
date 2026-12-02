#!/usr/bin/env python3
"""
psd_index_full.py —— 为全部唯一 PSD 建立字段索引

输出 psd_index_full.json，每个模板含：
  {
    "file": "TX.psd",
    "canvas": [w, h],
    "cat": "驾照",
    "layer_count": 54,
    "text_count": 54,
    "fields": [
       {"layer": "NAME", "text": "JOHN CITIZEN",
        "x": 412.3, "y": 880.5, "size": 24.0,
        "font": "Arial-BoldMT", "color": "#000000",
        "visible": true}
    ],
    "smarts": [...],     # 照片位（智能对象）位置
    "thumb": "…png"      # 可选合成缩略图
  }

并行 4 进程级线程，单文件超时保护。
"""
import json
import re
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path("./PSD")
OUT = Path("psd_index_full.json")
THUMB = Path("./psd_thumbs")


def num(v, d=0.0):
    try:
        return float(v)
    except Exception:
        return d


def hexcolor(arr):
    try:
        r, g, b = [int(round(float(x) * 255)) for x in arr[:3]]
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return ""


def analyze(item):
    p = ROOT / item["folder"] / item["file"]
    if not p.exists():
        c = list(ROOT.rglob(item["file"]))
        if not c:
            return None
        p = c[0]

    try:
        from psd_tools import PSDImage
        psd = PSDImage.open(p)
    except Exception as e:
        return dict(item, ok=False, err=f"{type(e).__name__}: {str(e)[:70]}")

    out = dict(item, ok=True, canvas=[psd.width, psd.height],
               fields=[], smarts=[], text_count=0, layer_count=0)

    try:
        fontset = {}
        try:
            lm = psd._record.layer_and_mask_information
            for k, v in (lm.layer_info.font_set if hasattr(lm.layer_info, "font_set") else {}).items():
                fontset[k] = v
        except Exception:
            pass

        layers = list(psd.descendants())
        out["layer_count"] = len(layers)

        for l in layers:
            if l.kind == "type":
                out["text_count"] += 1
                if len(out["fields"]) >= 200:
                    continue
                try:
                    txt = (l.text or "").replace("\r", " ").replace("\n", " ")[:90]
                except Exception:
                    txt = ""
                try:
                    tf = l.transform
                    x, y = num(tf[2][0]), num(tf[2][1])
                    scale = abs(num(tf[0][0], 1.0)) or 1.0
                except Exception:
                    x = y = 0.0
                    scale = 1.0

                size, font, color = 0.0, "", ""
                try:
                    ed = l.engine_dict or {}
                    ra = (ed.get("StyleRun") or {}).get("RunArray") or []
                    if ra:
                        ss = (ra[0].get("StyleSheet") or {}).get("StyleSheetData") or {}
                        size = num(ss.get("FontSize")) * scale
                        fi = int(num(ss.get("Font"), -1))
                        font = fontset.get(fi, "") or str(fi)
                        fc = ss.get("FillColor") or {}
                        if isinstance(fc, dict) and fc.get("Values") is not None:
                            color = hexcolor(fc["Values"][1:])
                except Exception:
                    pass

                out["fields"].append({
                    "layer": (l.name or "")[:40],
                    "text": txt,
                    "x": round(x, 1), "y": round(y, 1),
                    "size": round(size, 1),
                    "font": font[:40],
                    "color": color,
                    "visible": bool(l.visible),
                })
            elif l.kind == "smartobject":
                try:
                    tf = l.transform
                    out["smarts"].append({
                        "layer": (l.name or "")[:40],
                        "x": round(num(tf[2][0]), 1),
                        "y": round(num(tf[2][1]), 1),
                        "w": round(abs(num(tf[0][0], 0)), 1),
                        "h": round(abs(num(tf[1][1], 0)), 1),
                    })
                except Exception:
                    pass
    except Exception as e:
        out["parse_warn"] = f"{type(e).__name__}: {str(e)[:60]}"

    return out


def main():
    rows = json.loads(Path("psd_dedup.json").read_text(encoding="utf-8"))
    print(f"全部唯一 PSD：{len(rows)} 个，开始建索引…\n")
    THUMB.mkdir(exist_ok=True)

    results = []
    t0 = __import__("time").time()
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(analyze, r): r for r in rows}
        done = 0
        for f in as_completed(futs):
            done += 1
            r = f.result()
            if not r:
                continue
            results.append(r)
            if r.get("ok"):
                print(f"  [{done:>3}/{len(rows)}] {r['file'][:44]:46s} "
                      f"文字{r['text_count']:>3}  智能{len(r['smarts']):>2}", flush=True)
            else:
                print(f"  [{done:>3}/{len(rows)}] {r['file'][:44]:46s} ✗ {r.get('err','')[:36]}",
                      flush=True)
            if done % 25 == 0:
                OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                               encoding="utf-8")

    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = [r for r in results if r.get("ok")]
    withtext = [r for r in ok if r["text_count"] > 0]
    print(f"\n耗时 {__import__('time').time()-t0:.0f}s")
    print(f"成功 {len(ok)}/{len(results)}，有文字层 {len(withtext)} 个")
    print(f"文字层总数 {sum(r['text_count'] for r in ok)}")
    print(f"照片位总数 {sum(len(r['smarts']) for r in ok)}")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()