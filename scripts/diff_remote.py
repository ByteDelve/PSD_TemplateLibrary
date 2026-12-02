import os
import subprocess

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}"
          "/git/trees/main?recursive=1", timeout=60)
remote = {e["path"] for e in r.json()["tree"] if e["type"] == "blob"}

out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
local = {p for p in out.stdout.decode("utf-8").split("\0") if p}

missing = sorted(local - remote)
extra = sorted(remote - local)

print(f"本地 {len(local)} 个 | 远程 {len(remote)} 个")
print(f"\n未推送 {len(missing)} 个：")
for m in missing:
    size = os.path.getsize(m) if os.path.exists(m) else 0
    print(f"  {size:>9,} B  {m}")

if extra:
    print(f"\n远程多出 {len(extra)} 个：")
    for e in extra[:10]:
        print("  ", e)
