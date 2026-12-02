import os
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
base = ("https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/pages")

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

print("=== 触发构建")
r = s.post(f"{base}/builds", json={}, timeout=60)
print("   ", r.status_code)
if r.status_code not in (200, 201, 204):
    print("   ", r.text[:200])

print("\n=== 等待构建完成")
for i in range(25):
    time.sleep(10)
    r = s.get(f"{base}/builds/latest", timeout=40)
    if r.status_code == 200:
        b = r.json()
        st = b.get("status")
        print(f"  [{i+1:>2}] {st}")
        if st == "built":
            print("   完成:", b.get("commit"), b.get("duration"))
            break
        if st == "errored":
            print("   失败:", b.get("error", {}).get("message"))
            break
    else:
        print(f"  [{i+1:>2}] HTTP {r.status_code}")

print("\n=== Pages 信息")
r = s.get(base, timeout=30)
if r.status_code == 200:
    j = r.json()
    print("  url    :", j.get("html_url"))
    print("  status :", j.get("status"))
    print("  source :", j.get("source"))
    print("  cname  :", j.get("cname"))
