import json
import os
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/assets"
          "?per_page=100", timeout=60)
assets = {a["name"]: a for a in r.json()}
a = assets["certificates-01.zip"]
print("asset:", a["name"], a["size"], "id:", a["id"])

api_url = (f"https://api.github.com/repos/{OWNER}/{REPO}"
           f"/releases/assets/{a['id']}")

print("\n=== A. API 端点 + octet-stream（1MB）")
for i in range(3):
    s2 = curl_cffi.Session(impersonate="chrome")
    s2.headers.update({"Authorization": "Bearer " + tok,
                       "Accept": "application/octet-stream",
                       "User-Agent": "psd"})
    t = time.time()
    try:
        r = s2.get(api_url, timeout=60, headers={"Range": "bytes=0-1048575"},
                   allow_redirects=True)
        print(f"  {i+1}: {r.status_code} {len(r.content)/1048576:.2f} MB "
              f"{time.time()-t:.1f}s")
    except Exception as e:
        print(f"  {i+1}: ERR {type(e).__name__} {time.time()-t:.1f}s")
    time.sleep(1)

print("\n=== B. API 端点 8MB")
for i in range(2):
    s2 = curl_cffi.Session(impersonate="chrome")
    s2.headers.update({"Authorization": "Bearer " + tok,
                       "Accept": "application/octet-stream",
                       "User-Agent": "psd"})
    t = time.time()
    try:
        r = s2.get(api_url, timeout=120,
                   headers={"Range": "bytes=0-8388607"}, allow_redirects=True)
        print(f"  {i+1}: {r.status_code} {len(r.content)/1048576:.2f} MB "
              f"{time.time()-t:.1f}s")
    except Exception as e:
        print(f"  {i+1}: ERR {type(e).__name__} {time.time()-t:.1f}s")
    time.sleep(1)
