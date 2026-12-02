import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
user = "Angel-Gril"

# 老端点用 Basic 认证（username:token），2021 年宣布废弃，实测是否还活着
s = curl_cffi.Session(impersonate="chrome")
s.auth = (user, tok)
s.headers.update({"Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

payload = {
    "login": "PSD-Template-Library",
    "profile_name": "PSD Template Library",
    "admin": user,
}

for path in ["https://api.github.com/admin/organizations",
             "https://api.github.com/orgs"]:
    try:
        r = s.post(path, json=payload, timeout=45)
        print(f"POST {path} -> {r.status_code}")
        print("  ", r.text[:260].replace("\n", " "))
    except Exception as e:
        print(f"POST {path} -> ERR {type(e).__name__}")
    print()
