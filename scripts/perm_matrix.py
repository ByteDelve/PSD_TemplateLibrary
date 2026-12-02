import base64
import os
import urllib.parse

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = f"https://api.github.com/repos/{OWNER}/{REPO}"

print("=== 读取类")
r = s.get(f"{base}/contents/README_PSD.md", timeout=30)
print(f"  GET contents        {r.status_code}")

print("\n=== 写入类")
r = s.post(f"{base}/git/blobs",
           json={"content": base64.b64encode(b"x").decode(),
                 "encoding": "base64"}, timeout=30)
print(f"  POST git/blobs      {r.status_code} {r.text[:90]}")

r = s.put(f"{base}/contents/_perm_test.txt",
          json={"message": "perm test",
                "content": base64.b64encode(b"test").decode()}, timeout=30)
print(f"  PUT contents        {r.status_code} {r.text[:90]}")

r = s.post(f"{base}/git/refs",
           json={"ref": "refs/heads/_probe", "sha": "0" * 40}, timeout=30)
print(f"  POST git/refs       {r.status_code} {r.text[:90]}")

print("\n=== 元数据类")
r = s.get(f"{base}/actions/workflows", timeout=30)
print(f"  GET workflows       {r.status_code}")
r = s.get(f"{base}/hooks", timeout=30)
print(f"  GET hooks           {r.status_code}")
r = s.get(f"{base}/collaborators", timeout=30)
print(f"  GET collaborators   {r.status_code}")

print("\n=== 组织级")
r = s.get("https://api.github.com/orgs/ByteDelve/members", timeout=30)
print(f"  GET org members     {r.status_code}")
r = s.post("https://api.github.com/orgs/ByteDelve/repos",
           json={"name": "_probe2", "private": True}, timeout=30)
print(f"  POST create repo    {r.status_code} {r.text[:100]}")
