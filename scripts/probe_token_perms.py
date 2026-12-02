import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

print("=== 1) 读取 ByteDelve/PSD_TemplateLibrary")
r = s.get("https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary", timeout=30)
print("   ", r.status_code)
if r.status_code == 200:
    j = r.json()
    print("    permissions:", j.get("permissions"))

print("\n=== 2) 在 ByteDelve 建测试仓")
r = s.post("https://api.github.com/orgs/ByteDelve/repos",
           json={"name": "_probe_permission", "private": True,
                 "auto_init": True}, timeout=60)
print("   ", r.status_code, r.text[:160].replace("\n", " "))

if r.status_code in (200, 201):
    # 清理
    d = s.delete("https://api.github.com/repos/ByteDelve/_probe_permission",
                 timeout=60)
    print("    清理:", d.status_code)

print("\n=== 3) token 权限详情")
for path in ["/user", "/rate_limit"]:
    r = s.get("https://api.github.com" + path, timeout=30)
    print(f"   {path}: {r.status_code}")

print("\n=== 4) template-archive 组织信息")
r = s.get("https://api.github.com/orgs/template-archive", timeout=30)
print("   ", r.status_code)
if r.status_code == 200:
    j = r.json()
    print("    repos:", j.get("public_repos"), "| plan:", (j.get("plan") or {}).get("name"))

print("\n=== 5) 能否读 template-archive 的仓库")
r = s.get("https://api.github.com/repos/template-archive/digitalbreeding-template",
          timeout=30)
print("   ", r.status_code)
if r.status_code == 200:
    print("    permissions:", r.json().get("permissions"))
