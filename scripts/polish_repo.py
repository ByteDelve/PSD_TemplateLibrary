import json
import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = f"https://api.github.com/repos/{OWNER}/{REPO}"

print("=== 1) 仓库描述与主页")
r = s.patch(base, json={
    "description": "PSD 模板库：552 个 PSD 的图层索引 + 浏览器端字段编辑工作台（改文字/隐藏图层/换照片/导出 PNG·JPG）",
    "homepage": "",
    "has_issues": True,
    "has_wiki": False,
    "has_projects": False,
}, timeout=60)
print("   ", r.status_code)
if r.status_code == 200:
    j = r.json()
    print("    description:", j["description"][:60], "…")

print("\n=== 2) Topics")
r = s.put(f"{base}/topics", json={
    "names": ["psd", "photoshop", "template", "layer-index", "document-automation",
              "canvas", "psd-tools", "templating", "python", "browser-editor"]
}, timeout=60)
print("   ", r.status_code)
if r.status_code == 200:
    print("    topics:", r.json().get("names"))

print("\n=== 3) 组织 profile 仓库 .github")
r = s.post(f"https://api.github.com/orgs/{OWNER}/repos", json={
    "name": ".github",
    "description": "Organization profile",
    "private": False,
    "auto_init": True,
}, timeout=60)
print("    创建:", r.status_code)
if r.status_code == 201:
    print("    ", r.json()["full_name"])
elif r.status_code == 422:
    print("    （已存在）")

print("\n=== 4) 最终状态")
r = s.get(base, timeout=30)
j = r.json()
print(f"    {j['full_name']}")
print(f"    owner type : {j['owner']['type']}")
print(f"    private    : {j['private']}")
print(f"    branch     : {j['default_branch']}")
print(f"    desc       : {(j['description'] or '')[:70]}")
print(f"    url        : {j['html_url']}")
