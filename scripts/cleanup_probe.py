import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.delete("https://api.github.com/repos/ByteDelve/_perm_probe_repo",
             timeout=60)
print("delete _perm_probe_repo ->", r.status_code)

r = s.get("https://api.github.com/orgs/ByteDelve/repos?per_page=100", timeout=40)
print("\n组织仓库：")
for x in r.json():
    print(f"  {x['full_name']:38s} {x['size']:>7} KB  "
          f"{'private' if x['private'] else 'public'}")
