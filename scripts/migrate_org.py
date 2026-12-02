#!/usr/bin/env python3
"""
migrate_org.py —— 一条命令把仓库迁到指定组织（含改名校验）

前置：
  · 目标组织已在网页创建（GitHub 无建组织 API）
  · GH_TOKEN 是你的新 PAT（需 repo 权限，且是目标组织的成员/admin）

用法：
  set GH_TOKEN=ghp_xxx
  python scripts/migrate_org.py psd-template-library
  python scripts/migrate_org.py psd-template-library --rename psd-library
"""
import argparse
import json
import os
import sys
import time

import curl_cffi

CUR_OWNER = os.environ.get("GH_OWNER", "ByteDelve")
REPO = os.environ.get("GH_REPO", "PSD_TemplateLibrary")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target_org", help="目标组织名")
    ap.add_argument("--rename", help="迁移后把仓库改名")
    ap.add_argument("--token", default=os.environ.get("GH_TOKEN", ""))
    args = ap.parse_args()

    if not args.token:
        sys.exit("请设置 GH_TOKEN")

    s = curl_cffi.Session(impersonate="chrome")
    s.headers.update({"Authorization": "Bearer " + args.token,
                      "Accept": "application/vnd.github+json",
                      "User-Agent": "psd-migrate"})

    # 0) token 自检
    r = s.get("https://api.github.com/user", timeout=30)
    if r.status_code != 200:
        sys.exit(f"token 无效: {r.status_code} {r.text[:100]}")
    me = r.json()["login"]
    print(f"token 有效，身份 {me}")

    # 1) 目标组织存在且我有权限
    r = s.get(f"https://api.github.com/orgs/{args.target_org}", timeout=30)
    if r.status_code != 200:
        sys.exit(f"目标组织 {args.target_org} 不可访问: {r.status_code}\n"
                 f"  请先在 https://github.com/account/organizations/new 创建")
    print(f"目标组织 ✓ {args.target_org} "
          f"({r.json().get('public_repos')} 个公开仓库)")

    r = s.get(f"https://api.github.com/orgs/{args.target_org}"
              f"/memberships/{me}", timeout=30)
    if r.status_code == 200:
        role = r.json().get("role")
        print(f"  我的角色: {role}")
        if role != "admin":
            print("  警告：非 admin，可能无法转移")
    elif r.status_code == 404:
        sys.exit(f"  你不是 {args.target_org} 的成员")

    # 2) 转移
    src = f"{CUR_OWNER}/{REPO}"
    print(f"\n转移 {src} → {args.target_org}")
    r = s.post(f"https://api.github.com/repos/{src}/transfer",
               json={"new_owner": args.target_org}, timeout=180)
    print(f"  transfer -> {r.status_code}")
    if r.status_code not in (200, 202):
        print("  ", r.text[:300])
        sys.exit(1)

    # 3) 等转移完成
    new_repo = REPO
    for i in range(20):
        time.sleep(4)
        r = s.get(f"https://api.github.com/repos/{args.target_org}/{new_repo}",
                  timeout=60)
        if r.status_code == 200:
            print(f"  确认: {r.json()['full_name']}")
            break
        print(f"  等待 {i+1}/20 ({r.status_code})", flush=True)
    else:
        sys.exit("转移未确认，请手动检查")

    # 4) 可选改名
    if args.rename:
        print(f"\n改名 {new_repo} → {args.rename}")
        r = s.patch(f"https://api.github.com/repos/{args.target_org}/{new_repo}",
                    json={"name": args.rename}, timeout=60)
        if r.status_code == 200:
            new_repo = r.json()["name"]
            print(f"  成功: {r.json()['full_name']}")
        else:
            print(f"  失败: {r.status_code} {r.text[:150]}")

    url = f"https://github.com/{args.target_org}/{new_repo}"
    print(f"\n完成 → {url}")

    # 5) 提示更新本地 remote
    print("\n更新本地 remote：")
    print(f'  git remote set-url origin {url}.git')


if __name__ == "__main__":
    main()
