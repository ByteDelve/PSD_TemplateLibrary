import hashlib
import json
import os
from pathlib import Path

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
RID = 466961003

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}"
          "/assets?per_page=100", timeout=60)
assets = r.json()

print(f"{'分卷':32s}{'大小(MB)':>12}{'状态':>10}  digest")
print("-" * 78)
total = 0
for a in sorted(assets, key=lambda x: x["name"]):
    dg = (a.get("digest") or "").replace("sha256:", "")[:16]
    total += a["size"]
    print(f"{a['name']:32s}{a['size']/1048576:>12.1f}{a['state']:>10}  {dg}")

print("-" * 78)
print(f"{'合计':32s}{total/1073741824:>12.2f} GB")

# 与本地包对比
print("\n=== 本地包 vs 远程")
pkg = Path(".pkg")
for a in sorted(assets, key=lambda x: x["name"]):
    p = pkg / a["name"]
    if not p.exists():
        print(f"  {a['name']:32s} 本地缺失")
        continue
    lsz = p.stat().st_size
    mark = "一致" if lsz == a["size"] else f"不一致 本地{lsz} 远程{a['size']}"
    print(f"  {a['name']:32s} {mark}")
