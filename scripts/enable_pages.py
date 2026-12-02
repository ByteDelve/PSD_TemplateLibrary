import os
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = f"https://api.github.com/repos/{OWNER}/{REPO}/pages"

print("=== 当前 Pages 状态")
r = s.get(base, timeout=30)
print("  ", r.status_code)
if r.status_code == 200:
    j = r.json()
    print("   url:", j.get("html_url"))
    print("   source:", j.get("source"))
    print("   status:", j.get("status"))

print("\n=== 启用 Pages（main /site）")
r = s.post(base, json={
    "source": {"branch": "main", "path": "/site"},
    "build_type": "legacy",
}, timeout=90)
print("  ", r.status_code)
if r.status_code in (200, 201, 204):
    print("   已创建")
elif r.status_code == 409:
    print("   已存在，改为更新")
    r = s.put(base, json={"source": {"branch": "main", "path": "/site"},
                          "build_type": "legacy"}, timeout=90)
    print("   update:", r.status_code)
else:
    print("   ", r.text[:300])

print("\n=== 触发构建")
r = s.post(f"{base}/builds", json={}, timeout=60)
print("  build:", r.status_code)

print("\n=== 轮询构建状态")
for i in range(20):
    time.sleep(8)
    r = s.get(f"{base}/builds/latest", timeout=40)
    if r.status_code == 200:
        b = r.json()
        print(f"  [{i+1}] {b.get('status')}  {b.get('created_at')}")
        if b.get("status") == "built":
            print("   站点已发布:", b.get("url"))
            break
    else:
        print(f"  [{i+1}] {r.status_code}")
else:
    print("  仍在构建，稍后访问")

print("\n=== 最终地址")
r = s.get(base, timeout=30)
if r.status_code == 200:
    j = r.json()
    print("  ", j.get("html_url"))
    print("   status:", j.get("status"))
else:
    print("  ", r.status_code, r.text[:150])
