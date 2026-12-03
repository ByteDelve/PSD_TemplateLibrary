#!/usr/bin/env python3
"""
release_extra.py —— 把 mv_docs / kyc 也打进 Release

这两个目录不在 git 里（体积大），但含有采集成果：
  mv_docs  511 份预订确认单 + 证件 + 账单 + 字体（302 MB）
  kyc      Filzra 200 套底图/layout/overlay（243 MB）

一起上传后，任何机器都能从 Release 完整还原。
"""
import hashlib
import os
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
RID = 466961003          # 复用 psd-v1
ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / ".pkg_extra"

TARGETS = [
    ("mv-docs-01", "mv_docs"),
    ("kyc-assets-01", "kyc"),
    ("fonts-01", "fonts"),
]

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

PKG.mkdir(exist_ok=True)
r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}"
          "/assets?per_page=100", timeout=60)
existing = {a["name"]: a for a in r.json()}

upload_url = (f"https://uploads.github.com/repos/{OWNER}/{REPO}"
              f"/releases/{RID}/assets")

for name, src in TARGETS:
    base = ROOT / src
    if not base.exists():
        print(f"跳过 {src}（不存在）")
        continue
    files = [p for p in base.rglob("*") if p.is_file()]
    raw = sum(p.stat().st_size for p in files)
    print(f"\n{name}: {len(files)} 个文件 {raw/1048576:.1f} MB")

    zipname = f"{name}.zip"
    dest = PKG / zipname
    if not dest.exists():
        tmp = dest.with_suffix(".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in files:
                z.write(p, str(Path(src) / p.relative_to(base)))
        tmp.rename(dest)
    zsize = dest.stat().st_size
    print(f"  压缩 {zsize/1048576:.1f} MB")

    if zipname in existing and existing[zipname]["state"] == "uploaded":
        print("  已存在，跳过上传")
        continue

    data = dest.read_bytes()
    t0 = time.time()
    for attempt in range(3):
        try:
            rr = s.post(f"{upload_url}?name={zipname}", data=data,
                        headers={"Content-Type": "application/octet-stream"},
                        timeout=7200)
            if rr.status_code in (200, 201):
                dt = time.time() - t0
                print(f"  ✓ 上传完成 {dt/60:.1f} 分钟 "
                      f"{zsize/1048576/dt:.2f} MB/s")
                break
            print(f"  {rr.status_code} {rr.text[:120]}")
        except Exception as e:
            print(f"  异常 {type(e).__name__}")
        time.sleep(5)
    else:
        print("  ✗ 上传失败")

print("\n=== 完成")
