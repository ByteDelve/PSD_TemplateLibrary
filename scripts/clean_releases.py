import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = "https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/releases"
r = s.get(base, timeout=40)
print("现有 release:", r.status_code)
for x in r.json():
    rid = x["id"]
    print(f"  {rid}  {x['tag_name']}  draft={x['draft']}")
    d = s.delete(f"{base}/{rid}", timeout=60)
    print(f"    delete -> {d.status_code}")
