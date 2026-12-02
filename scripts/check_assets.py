import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = "https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/releases"
r = s.get(base, timeout=40)
for x in r.json():
    rid = x["id"]
    print(f"release {rid}  tag={x['tag_name']}  draft={x['draft']}")
    a = s.get(f"{base}/{rid}/assets?per_page=100", timeout=60)
    total = 0
    for z in a.json():
        total += z["size"]
        print(f"   {z['name']:30s} {z['size']/1048576:>8.1f} MB  {z['state']}")
    print(f"   小计 {total/1073741824:.2f} GB / 目标 5.31 GB")
