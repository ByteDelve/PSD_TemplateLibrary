import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

print("=== 组织成员身份 ===")
for org in ["template-archive", "ByteDelve", "DrawBoxAssets"]:
    r = s.get(f"https://api.github.com/orgs/{org}/memberships/Angel-Gril",
              timeout=30)
    if r.status_code == 200:
        j = r.json()
        print(f"  {org:20s} 是成员  role={j.get('role')} state={j.get('state')}")
    else:
        print(f"  {org:20s} 不是成员或无权查看  HTTP {r.status_code}")

print("\n=== 组织详情 ===")
for org in ["template-archive", "ByteDelve", "DrawBoxAssets"]:
    r = s.get(f"https://api.github.com/orgs/{org}", timeout=30)
    if r.status_code == 200:
        j = r.json()
        print(f"  {org:20s} repos={j.get('public_repos')}  "
              f"desc={j.get('description')!r}")
