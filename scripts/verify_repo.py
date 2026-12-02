import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get("https://api.github.com/repos/Angel-Gril/PSD_TemplateLibrary"
          "/git/trees/main?recursive=1", timeout=60)
paths = {e["path"]: e.get("size", 0) for e in r.json()["tree"]
         if e["type"] == "blob"}

key = ["README_PSD.md", "psd_server.py", "psd_studio.html", "start_psd.bat",
       ".gitignore", "psd_manifest.json", "psd_index_full.json",
       "docs/SOURCES.md", "scripts/sync_psd.py", "scripts/psd_index_full.py"]

print("=== 关键文件")
for k in key:
    mark = "OK  " if k in paths else "MISS"
    print(f"  {mark} {k:32s} {paths.get(k, 0):>9,} B")

print()
print("文件总数:", len(paths))
print("PSD 本体是否误入:", any(p.startswith("PSD/") for p in paths))