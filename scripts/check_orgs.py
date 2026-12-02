import json
import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

for org in ["DrawBoxAssets", "ByteDelve"]:
    r = s.get(f"https://api.github.com/orgs/{org}", timeout=40)
    if r.status_code == 200:
        j = r.json()
        plan = (j.get("plan") or {}).get("name")
        print(f"{org}: OK  public_repos={j.get('public_repos')}  plan={plan}")
    else:
        print(f"{org}: HTTP {r.status_code} {r.text[:100]}")
        continue

    r2 = s.get(f"https://api.github.com/orgs/{org}/repos?per_page=100", timeout=40)
    if r2.status_code == 200:
        names = [x["name"] for x in r2.json()]
        print(f"   仓库 {len(names)} 个: {names[:10]}")
    else:
        print(f"   仓库查询 {r2.status_code}")

    r3 = s.get(f"https://api.github.com/orgs/{org}/memberships/Angel-Gril",
               timeout=40)
    if r3.status_code == 200:
        j3 = r3.json()
        print(f"   我的角色: {j3.get('role')} state={j3.get('state')}")
    else:
        print(f"   角色查询 {r3.status_code}")
    print()
