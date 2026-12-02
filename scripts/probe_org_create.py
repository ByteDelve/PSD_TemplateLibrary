import json
import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

# 1) 目标名字是否空闲
for name in ["psd-template-library", "template-archive", "psd-library",
             "psdtempl", "templatelib"]:
    r = s.get(f"https://api.github.com/orgs/{name}", timeout=30)
    r2 = s.get(f"https://api.github.com/users/{name}", timeout=30)
    print(f"{name:24s} org={r.status_code} user={r2.status_code}")

# 2) GraphQL 有无 createOrganization
query = """
mutation {
  createOrganization(input: {login: "psd-template-library"}) {
    organization { login }
  }
}
"""
r = s.post("https://api.github.com/graphql", json={"query": query}, timeout=40)
print("\nGraphQL createOrganization ->", r.status_code)
print("  ", r.text[:300].replace("\n", " "))

# 3) PATCH /orgs 能否改 login（重命名）
r = s.patch("https://api.github.com/orgs/ByteDelve",
            json={"login": "psd-template-library"}, timeout=40)
print("\nPATCH /orgs/ByteDelve rename ->", r.status_code)
print("  ", r.text[:220].replace("\n", " "))
