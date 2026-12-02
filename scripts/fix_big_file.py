import base64
import os
import time
import urllib.parse

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
path = "psd_catalog.json"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

raw = open(path, "rb").read()
print(f"{path}: {len(raw):,} B  base64≈{len(raw)*4//3:,} B")

url = (f"https://api.github.com/repos/{OWNER}/{REPO}/contents/"
       + urllib.parse.quote(path))

r = s.get(url, timeout=60)
existing = r.json().get("sha") if r.status_code == 200 else None
print("已存在:", r.status_code, existing)

body = {"message": "add psd_catalog.json (full product catalog)",
        "content": base64.b64encode(raw).decode()}
if existing:
    body["sha"] = existing

for i in range(4):
    rr = s.put(url, json=body, timeout=300)
    if rr.status_code in (200, 201):
        print("上传成功:", rr.json()["commit"]["sha"][:12])
        break
    print(f"  第 {i+1} 次: {rr.status_code} {rr.text[:140]}")
    try:
        if rr.status_code == 422 and "sha" in rr.text:
            body["sha"] = s.get(url, timeout=60).json().get("sha")
    except Exception:
        pass
    time.sleep(5)
else:
    print("仍失败")
