#!/usr/bin/env python3
"""
release_psd.py —— 把 PSD 打包上传到 GitHub Releases

为什么用 Releases：
  · 单附件上限 2 GB，远高于 Git 的 100 MB
  · 附件不计入仓库大小
  · 有稳定的公开下载 URL，随时可取
  · 免费

流程：
  1. 按分类打包（zip 压缩，level 6，实测省 32%）
  2. 上传到指定 release（可断点续传，已传的跳过）
  3. 生成 download 脚本与 manifest

用法：
  set GH_TOKEN=...
  python scripts/release_psd.py            # 打包并上传
  python scripts/release_psd.py --plan     # 只看打包计划
"""
import hashlib
import json
import os
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import curl_cffi

OWNER = os.environ.get("GH_OWNER", "ByteDelve")
REPO = os.environ.get("GH_REPO", "PSD_TemplateLibrary")
TAG = "psd-v1"

TOKEN = os.environ.get("GH_TOKEN", "").strip()
ROOT = Path(__file__).resolve().parent.parent
PSD = ROOT / "PSD"
PKG = ROOT / ".pkg"
MANIFEST = ROOT / "psd_release_manifest.json"

MAX_PART = 1_800 * 1024 * 1024  # 留出余量，release 单附件上限 2GB
_lock = threading.Lock()

# 附件名必须是 ASCII，否则上传 URL 会把中文吞掉导致重名
SLUG = {
    "人证": "certificates",
    "人证-mrverify": "certificates-mrverify",
    "人证-roposh": "certificates-roposh",
    "人证-wpm": "certificates-wpm",
    "人证-新": "certificates-new",
    "其他": "other",
    "宠物护照": "pet-passport",
    "机构工牌": "badges",
    "_root": "misc",
}


SLUG_LABEL = {
    "certificates": "证件（护照/驾照/签证/SSN）",
    "certificates-mrverify": "美国州驾照 · SSN · 军人证件",
    "certificates-roposh": "加州/纽约/德州 · 巴基斯坦护照",
    "certificates-wpm": "媒体库补采：各国护照 · 防伪分层",
    "certificates-new": "缅甸/伊朗银行卡 · 新加坡保单",
    "other": "其他（banner/合同/证书/账单）",
    "pet-passport": "宠物护照（90 国版式参考）",
    "badges": "机构工牌（警局/消防/医院/律所）",
}


def slug(cat):
    if cat in SLUG:
        return SLUG[cat]
    # 兜底：非 ASCII 一律转 unicode 码点
    return "".join(c if c.isascii() and (c.isalnum() or c in "-_")
                   else f"u{ord(c):04x}" for c in cat)


def plan():
    """按分类分组，单卷超 1.8GB 就切分"""
    groups = {}
    for p in sorted(PSD.rglob("*.psd")):
        rel = p.relative_to(PSD)
        cat = rel.parts[0] if len(rel.parts) > 1 else "_root"
        groups.setdefault(cat, []).append(p)

    vols = []
    for cat, files in groups.items():
        files.sort()
        cur, cur_size, idx = [], 0, 1
        for f in files:
            sz = f.stat().st_size
            if cur and cur_size + sz > MAX_PART:
                vols.append((f"{slug(cat)}-{idx:02d}", cur, cur_size))
                cur, cur_size, idx = [], 0, idx + 1
            cur.append(f)
            cur_size += sz
        if cur:
            vols.append((f"{slug(cat)}-{idx:02d}", cur, cur_size))

    return vols


def sha256_file(p, chunk=4 * 1024 * 1024):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def build(vol):
    name, files, raw = vol
    dest = PKG / f"{name}.zip"
    if dest.exists():
        return dest, len(files), raw, dest.stat().st_size, True
    tmp = dest.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in files:
            z.write(f, str(f.relative_to(PSD)))
    tmp.rename(dest)
    return dest, len(files), raw, dest.stat().st_size, False


def main():
    if not TOKEN:
        sys.exit("请设置 GH_TOKEN")

    vols = plan()
    total_raw = sum(v[2] for v in vols)
    print(f"打包计划：{len(vols)} 卷，原始 {total_raw/1073741824:.2f} GB\n")
    for name, files, raw in vols:
        print(f"  {name:26s} {len(files):>4} 个  {raw/1048576:>8.1f} MB")

    if "--plan" in sys.argv:
        return

    PKG.mkdir(exist_ok=True)

    print(f"\n=== 打包（{len(vols)} 卷，并行 3）")
    built = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(build, v): v for v in vols}
        done = 0
        for fu in as_completed(futs):
            done += 1
            dest, n, raw, zsize, cached = fu.result()
            built.append(dest)
            print(f"  [{done}/{len(vols)}] {'缓存' if cached else '新建'} "
                  f"{dest.name:26s} {zsize/1048576:>8.1f} MB", flush=True)

    total_zip = sum(p.stat().st_size for p in built)
    print(f"\n压缩后合计 {total_zip/1073741824:.2f} GB "
          f"（{total_zip/total_raw*100:.1f}%）")

    # 建 release
    s = curl_cffi.Session(impersonate="chrome")
    s.headers.update({"Authorization": "Bearer " + TOKEN,
                      "Accept": "application/vnd.github+json",
                      "User-Agent": "psd"})

    print("\n=== 创建 release")
    r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/tags/{TAG}",
              timeout=60)
    if r.status_code == 200:
        rel = r.json()
        print("  已存在 id:", rel["id"])
    else:
        r = s.post(f"https://api.github.com/repos/{OWNER}/{REPO}/releases", json={
            "tag_name": TAG,
            "name": "PSD 素材包 v1",
            "body": (
                "552 个 PSD 模板源文件，按分类分卷打包。\n\n"
                "**下载后运行** `python scripts/from_release.py` 自动解压到 `PSD/`。\n\n"
                "| 分卷 | 内容 |\n|---|---|\n"
                + "\n".join(
                    f"| `{v[0]}.zip` | "
                    f"{SLUG_LABEL.get(v[0].rsplit('-', 1)[0], v[0].rsplit('-', 1)[0])}"
                    f"（{len(v[1])} 个 · {v[2]/1048576:.0f} MB） |"
                    for v in vols)
            ),
            "draft": False,
            "prerelease": False,
        }, timeout=120)
        if r.status_code not in (200, 201):
            sys.exit(f"release 创建失败: {r.status_code} {r.text[:200]}")
        rel = r.json()
        print("  创建 id:", rel["id"])

    upload_url = rel["upload_url"].split("{")[0]

    # 已有资产
    r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{rel['id']}"
              "/assets?per_page=100", timeout=60)
    existing = {a["name"]: a for a in r.json()} if r.status_code == 200 else {}
    print(f"  已上传 {len(existing)} 个")

    # 上传
    todo = [(p, p.name) for p in built if p.name not in existing]
    print(f"\n=== 上传 {len(todo)} 个")
    total_up = sum(p.stat().st_size for p, _ in todo)
    t0 = time.time()
    done_bytes = [0]

    def up(task):
        p, name = task
        size = p.stat().st_size
        with open(p, "rb") as f:
            data = f.read()
        for attempt in range(3):
            try:
                rr = s.post(f"{upload_url}?name={name}", data=data,
                            headers={"Content-Type": "application/octet-stream"},
                            timeout=7200)
                if rr.status_code in (200, 201):
                    with _lock:
                        done_bytes[0] += size
                        el = time.time() - t0
                        print(f"  ✓ {name:28s} {size/1048576:>7.1f} MB  "
                              f"{done_bytes[0]/1048576/el:.2f} MB/s", flush=True)
                    return name, True
            except Exception:
                pass
            time.sleep(5)
        with _lock:
            print(f"  ✗ {name}", flush=True)
        return name, False

    ok = 0
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(up, t) for t in todo]
        for fu in as_completed(futs):
            if fu.result()[1]:
                ok += 1

    # 写 manifest
    r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{rel['id']}"
              "/assets?per_page=100", timeout=60)
    assets = r.json() if r.status_code == 200 else []
    MANIFEST.write_text(json.dumps({
        "release": f"https://github.com/{OWNER}/{REPO}/releases/tag/{TAG}",
        "total_raw_bytes": total_raw,
        "total_zip_bytes": total_zip,
        "volumes": [{
            "name": a["name"],
            "size": a["size"],
            "url": a["browser_download_url"],
        } for a in assets],
        "files": [str(p.relative_to(PSD)).replace("\\", "/")
                  for p in sorted(PSD.rglob("*.psd"))],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n=== 完成 {ok}/{len(todo)}  用时 {(time.time()-t0)/60:.0f} 分钟")
    print(f"  release: https://github.com/{OWNER}/{REPO}/releases/tag/{TAG}")
    print(f"  manifest: {MANIFEST.name} ({len(assets)} 个资产)")


if __name__ == "__main__":
    main()