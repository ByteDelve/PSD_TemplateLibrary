#!/usr/bin/env python3
"""
check_token.py —— 检查 GitHub token 是否够用

用法：
  set GH_TOKEN=github_pat_xxx
  python scripts/check_token.py [组织名] [仓库名]

不传参数时默认检查 template-archive / PSD_TemplateLibrary。
"""
import base64
import os
import sys

import curl_cffi

OWNER = sys.argv[1] if len(sys.argv) > 1 else "template-archive"
REPO = sys.argv[2] if len(sys.argv) > 2 else "PSD_TemplateLibrary"

tok = os.environ.get("GH_TOKEN", "").strip()
if not tok:
    sys.exit("请先设置 GH_TOKEN 环境变量")

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "perm-check",
                  "X-GitHub-Api-Version": "2022-11-28"})

ok, bad = [], []


def chk(label, resp, need=(200, 201)):
    good = resp is not None and resp.status_code in need
    code = resp.status_code if resp else "ERR"
    (ok if good else bad).append((label, code))
    mark = "OK  " if good else "FAIL"
    print(f"  [{mark}] {label:38s} {code}")
    return good


print("=" * 62)
print(f"检查 token 对 {OWNER}/{REPO}")
print("=" * 62)

# 身份
r = s.get("https://api.github.com/user", timeout=30)
if not chk("读身份 /user", r):
    print("\ntoken 无效，后面的检查无意义")
    sys.exit(1)
me = r.json()["login"]
print(f"       身份: {me}")

print("\n--- 仓库级 ---")
r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}", timeout=30)
exists = chk("读仓库元信息", r)

if exists:
    # 写文件（最关键）
    r = s.put(f"https://api.github.com/repos/{OWNER}/{REPO}/contents/.perm_probe",
              json={"message": "perm probe",
                    "content": base64.b64encode(b"probe").decode()}, timeout=30)
    can_write = chk("写文件 Contents:write", r)
    if can_write:
        # 删掉探针
        try:
            sha = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}"
                        "/contents/.perm_probe", timeout=30).json().get("sha")
            if sha:
                s.request("DELETE",
                          f"https://api.github.com/repos/{OWNER}/{REPO}"
                          f"/contents/.perm_probe",
                          json={"message": "cleanup", "sha": sha}, timeout=30)
                print("       （探针已清理）")
        except Exception:
            pass

    r = s.post(f"https://api.github.com/repos/{OWNER}/{REPO}/git/blobs",
               json={"content": base64.b64encode(b"x").decode(),
                     "encoding": "base64"}, timeout=30)
    chk("建 blob（git data）", r)

print("\n--- 组织级 ---")
r = s.get(f"https://api.github.com/orgs/{OWNER}", timeout=30)
org_ok = chk("读组织信息", r)

if org_ok:
    r = s.post(f"https://api.github.com/orgs/{OWNER}/repos",
               json={"name": "_perm_probe_repo", "private": True,
                     "auto_init": False}, timeout=60)
    can_create = chk("在组织下建仓库", r)
    if can_create:
        s.request("DELETE",
                  f"https://api.github.com/repos/{OWNER}/_perm_probe_repo",
                  timeout=60)
        print("       （探针仓库已删除）")

    r = s.patch(f"https://api.github.com/orgs/{OWNER}",
                json={"description": "PSD 模板归档"}, timeout=30)
    chk("改组织设置 Administration:write", r)

print("\n" + "=" * 62)
print(f"通过 {len(ok)} 项，失败 {len(bad)} 项")
if bad:
    print("\n需要补的权限：")
    for label, code in bad:
        print(f"  - {label}  ({code})")
    print("\n修复方法：")
    print("  https://github.com/settings/personal-access-tokens")
    print("  → 点 token 名 → Edit")
    print("  → Resource owner 选目标组织")
    print("  → Repository permissions:")
    print("       Contents        : Read and write   ← 推送文件必须")
    print("       Administration  : Read and write   ← 建仓/改设置必须")
    print("       Metadata        : Read-only        ← 自动勾选")
    print("  → Organization permissions:")
    print("       Administration  : Read and write   ← 组织下建仓必须")
    print("  → Save，组织若要求审批需点 Approve")
else:
    print("\n权限充足，可以推送。")
