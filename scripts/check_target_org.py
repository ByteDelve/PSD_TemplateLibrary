import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

names = ["psd-template-library", "psd-library", "template-archive",
         "psdtempl", "PSD-Template-Library", "DrawBoxAssets", "ByteDelve"]

for n in names:
    r = s.get(f"https://api.github.com/orgs/{n}", timeout=30)
    if r.status_code == 200:
        j = r.json()
        print(f"{n:26s} OK    public_repos={j.get('public_repos')}")
    else:
        print(f"{n:26s} HTTP {r.status_code}")
