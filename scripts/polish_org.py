import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.patch("https://api.github.com/orgs/ByteDelve", json={
    "name": "ByteDelve",
    "description": "文档模板工程：PSD 图层解析、浏览器端渲染、模板库管理",
    "blog": "",
    "location": "",
    "has_organization_projects": True,
    "has_repository_projects": True,
    "default_repository_permission": "read",
    "members_can_create_repositories": True,
}, timeout=60)
print("PATCH /orgs/ByteDelve ->", r.status_code)
if r.status_code == 200:
    j = r.json()
    print("  name       :", j.get("name"))
    print("  description:", j.get("description"))
    print("  repos      :", j.get("public_repos"))
else:
    print(" ", r.text[:250])

print("\n=== 组织仓库列表")
r = s.get("https://api.github.com/orgs/ByteDelve/repos?per_page=100", timeout=40)
for x in r.json():
    print(f"  {x['full_name']:36s} {x['size']:>7} KB  "
          f"{'private' if x['private'] else 'public'}")
