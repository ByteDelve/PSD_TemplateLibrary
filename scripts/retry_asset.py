import os
import time
from pathlib import Path

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
RID = 466961003
NAME = "pet-passport-02.zip"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

# 删掉卡住的 starter 资产
base = f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}/assets"
r = s.get(f"{base}?per_page=100", timeout=60)
for a in r.json():
    if a["name"] == NAME:
        print(f"删除 spinner {a['name']} state={a['state']}")
        d = s.delete(f"{base}/{a['id']}", timeout=60)
        print("  ->", d.status_code)

p = Path(".pkg") / NAME
size = p.stat().st_size
print(f"\n重新上传 {NAME}  {size/1048576:.1f} MB")

upload_url = (f"https://uploads.github.com/repos/{OWNER}/{REPO}"
              f"/releases/{RID}/assets")
data = p.read_bytes()

t0 = time.time()
for attempt in range(5):
    try:
        print(f"  第 {attempt+1} 次…", flush=True)
        r = s.post(f"{upload_url}?name={NAME}", data=data,
                   headers={"Content-Type": "application/octet-stream"},
                   timeout=10800)
        print(f"  -> {r.status_code}")
        if r.status_code in (200, 201):
            dt = time.time() - t0
            print(f"  ✓ 完成 {dt/60:.1f} 分钟 {size/1048576/dt:.2f} MB/s")
            print("  url:", r.json()["browser_download_url"])
            break
        print("  ", r.text[:200])
    except Exception as e:
        print(f"  异常 {type(e).__name__}: {str(e)[:100]}")
    time.sleep(10)
else:
    print("多次失败")

# 复核
r = s.get(f"{base}?per_page=100", timeout=60)
total = 0
for a in r.json():
    total += a["size"] if a["state"] == "uploaded" else 0
    print(f"  {a['name']:30s} {a['size']/1048576:>8.1f} MB  {a['state']}")
print(f"\n已完成 {total/1073741824:.2f} GB")
