import json
from pathlib import Path

m = json.loads(Path("psd_release_manifest.json").read_text(encoding="utf-8"))
print("manifest 分卷与 digest")
for v in m["volumes"]:
    print(f"  {v['name']:30s} {v['size']/1048576:>8.1f} MB  "
          f"sha256={(v.get('sha256') or '')[:16]}")
print(f"\n文件清单 {len(m['files'])} 条")
print(f"原始 {m['total_raw_bytes']/1073741824:.2f} GB  "
      f"压缩 {m['total_zip_bytes']/1073741824:.2f} GB")
