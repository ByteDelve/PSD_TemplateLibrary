import base64
import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER = "ByteDelve"
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

readme = open("org_profile_README.md", "rb").read()
path = "profile/README.md"
url = f"https://api.github.com/repos/{OWNER}/.github/contents/{path}"

r = s.get(url, timeout=30)
sha = r.json().get("sha") if r.status_code == 200 else None
print("已存在:", r.status_code, sha)

body = {"message": "添加组织 profile 介绍",
        "content": base64.b64encode(readme).decode()}
if sha:
    body["sha"] = sha

r = s.put(url, json=body, timeout=120)
print("上传:", r.status_code)
if r.status_code in (200, 201):
    print("  commit:", r.json()["commit"]["sha"][:12])
    print(f"  预览: https://github.com/{OWNER}")
else:
    print("  ", r.text[:200])
