import os
import shutil
from pathlib import Path

import curl_cffi

OLD = Path(".pkg_old")
NEW = Path(".pkg")

MAP = {
    "人证-01.zip": "certificates-01.zip",
    "人证-mrverify-01.zip": "certificates-mrverify-01.zip",
    "人证-roposh-01.zip": "certificates-roposh-01.zip",
    "人证-wpm-01.zip": "certificates-wpm-01.zip",
    "人证-新-01.zip": "certificates-new-01.zip",
    "其他-01.zip": "other-01.zip",
    "宠物护照-01.zip": "pet-passport-01.zip",
    "宠物护照-02.zip": "pet-passport-02.zip",
    "宠物护照-03.zip": "pet-passport-03.zip",
    "机构工牌-01.zip": "badges-01.zip",
}

NEW.mkdir(exist_ok=True)
print("=== 重命名")
for old, new in MAP.items():
    src = OLD / old
    dst = NEW / new
    if src.exists() and not dst.exists():
        shutil.move(str(src), str(dst))
        print(f"  {old:26s} -> {new}")
    elif dst.exists():
        print(f"  {new:26s} 已存在")
    else:
        print(f"  {old:26s} 缺失")

print("\n=== 清理错误命名的附件")
tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = "https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/releases"
r = s.get(base, timeout=40)
for x in r.json():
    rid = x["id"]
    a = s.get(f"{base}/{rid}/assets?per_page=100", timeout=60)
    for z in a.json():
        d = s.delete(f"{base}/assets/{z['id']}", timeout=60)
        print(f"  删除 {z['name']:30s} -> {d.status_code}")

print("\n=== 本地包清单")
for p in sorted(NEW.glob("*.zip")):
    print(f"  {p.name:30s} {p.stat().st_size/1048576:>8.1f} MB")
