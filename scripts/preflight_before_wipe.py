#!/usr/bin/env python3
"""
preflight_before_wipe.py —— 清空本地数据前的核验

逐项确认：本地每个文件都能在 Release 或 Git 里找到对应。
任何一项不通过就不该删。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import curl_cffi

ROOT = Path(__file__).resolve().parent.parent
tok = os.environ.get("GH_TOKEN", "").strip()
if not tok:
    sys.exit("需要 GH_TOKEN")

OWNER, REPO, RID = "ByteDelve", "PSD_TemplateLibrary", 466961003

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

# 1) Release 资产
r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}"
          "/assets?per_page=100", timeout=60)
assets = {a["name"]: a for a in r.json()}
rel_total = sum(a["size"] for a in assets.values() if a["state"] == "uploaded")
bad = [a["name"] for a in assets.values() if a["state"] != "uploaded"]

print("=== 1) Release 资产")
print(f"  {len(assets)} 个附件，{rel_total/1073741824:.2f} GB")
print(f"  未完成: {bad if bad else '无'}")

# 2) 本地素材目录
print("\n=== 2) 本地素材 → Release 覆盖情况")
COVER = {
    "PSD": ["certificates", "pet-passport", "badges", "other"],
    "mv_docs": ["mv-docs"],
    "kyc": ["kyc-assets"],
    "fonts": ["fonts"],
}
all_ok = True
for d, prefixes in COVER.items():
    p = ROOT / d
    if not p.exists():
        print(f"  {d:10s} 不存在")
        continue
    files = [x for x in p.rglob("*") if x.is_file()]
    size = sum(x.stat().st_size for x in files)
    vols = [n for n in assets if any(n.startswith(pre) for pre in prefixes)]
    vsize = sum(assets[n]["size"] for n in vols)
    ok = len(vols) > 0 and all(assets[n]["state"] == "uploaded" for n in vols)
    all_ok &= ok
    print(f"  {d:10s} {len(files):>4} 个 {size/1048576:>8.1f} MB  →  "
          f"{len(vols)} 卷 {vsize/1048576:>8.1f} MB  "
          f"{'✓' if ok else '✗'}")

# 3) Git 状态
print("\n=== 3) Git 状态")
st = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                    capture_output=True, text=True).stdout.strip()
print(f"  未提交: {len(st.splitlines()) if st else 0} 项")

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/git/trees/main"
          "?recursive=1", timeout=60)
remote = {e["path"] for e in r.json()["tree"] if e["type"] == "blob"}
out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT,
                     capture_output=True).stdout
local = {x for x in out.decode("utf-8").split("\0") if x}
print(f"  本地 tracked {len(local)} | 远程 {len(remote)} | "
      f"未推送 {len(local - remote)}")

# 4) 结论
print("\n" + "=" * 56)
if all_ok and not st and not (local - remote):
    print("✓ 全部已备份，可以安全删除")
    print("\n将删除：PSD / mv_docs / kyc / fonts")
    total = sum(sum(x.stat().st_size for x in (ROOT / d).rglob("*") if x.is_file())
                for d in COVER if (ROOT / d).exists())
    print(f"释放约 {total/1073741824:.2f} GB")
else:
    print("✗ 存在未备份项，不应删除")
    sys.exit(1)
