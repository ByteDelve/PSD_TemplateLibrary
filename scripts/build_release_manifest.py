import json
import os
from pathlib import Path

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
RID = 466961003
TAG = "psd-v1"
ROOT = Path(__file__).resolve().parent.parent
PSD = ROOT / "PSD"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}"
          "/assets?per_page=100", timeout=60)
assets = r.json()

files = sorted(str(p.relative_to(PSD)).replace("\\", "/")
               for p in PSD.rglob("*.psd"))
raw = sum(p.stat().st_size for p in PSD.rglob("*.psd"))
zsum = sum(a["size"] for a in assets if a["state"] == "uploaded")

manifest = {
    "release": f"https://github.com/{OWNER}/{REPO}/releases/tag/{TAG}",
    "tag": TAG,
    "total_files": len(files),
    "total_raw_bytes": raw,
    "total_zip_bytes": zsum,
    "volumes": sorted([{
        "name": a["name"],
        "size": a["size"],
        "sha256": (a.get("digest") or "").replace("sha256:", ""),
        "url": a["browser_download_url"],
        "state": a["state"],
    } for a in assets], key=lambda x: x["name"]),
    "files": files,
}

dest = ROOT / "psd_release_manifest.json"
dest.write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                encoding="utf-8")

print(f"清单已写出：{dest.name}")
print(f"  分卷 {len(manifest['volumes'])} 个，{zsum/1073741824:.2f} GB")
print(f"  文件 {len(files)} 个，原始 {raw/1073741824:.2f} GB")
print(f"  压缩率 {zsum/raw*100:.1f}%")
print()
for v in manifest["volumes"]:
    print(f"  {v['name']:30s} {v['size']/1048576:>8.1f} MB  {v['state']}")
