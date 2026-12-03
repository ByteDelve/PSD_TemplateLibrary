#!/usr/bin/env python3
"""
push_via_api.py —— 用 GitHub Git Data API 推送仓库

背景：本机到 github.com 的 Git 端口被重置（push 走不通），
但 api.github.com 正常。因此改走 REST：
  blobs → tree → commit → ref

用法：
  set GH_TOKEN=ghp_xxx
  python scripts/push_via_api.py
"""
import base64
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import curl_cffi

OWNER = os.environ.get("GH_OWNER", "ByteDelve")
REPO = os.environ.get("GH_REPO", "PSD_TemplateLibrary")
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parent.parent
MESSAGE = "PSD 模板库：工作台 + 552 个模板索引 + 采集工具与来源文档"

TOKEN = os.environ.get("GH_TOKEN", "").strip()
if not TOKEN:
    sys.exit("请先设置 GH_TOKEN 环境变量")


def sess():
    s = curl_cffi.Session(impersonate="chrome")
    s.headers.update({
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/vnd.github+json",
        "User-Agent": "psd-studio-pusher",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    return s


def req(s, method, path, **kw):
    url = path if path.startswith("http") else API + path
    for attempt in range(4):
        try:
            r = s.request(method, url, timeout=120, **kw)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(3 * (attempt + 1))
                continue
            return r
        except Exception:
            time.sleep(3 * (attempt + 1))
    return None


def list_files():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT,
                         capture_output=True, check=True).stdout
    files = [p for p in out.decode("utf-8").split("\0") if p]
    return files


BIG = 12 * 1024 * 1024  # 超过 12MB 的走 Contents API


def make_blob(s, path):
    p = ROOT / path
    raw = p.read_bytes()
    if len(raw) > BIG:
        return path, None, "BIG"
    b64 = base64.b64encode(raw).decode("ascii")
    r = req(s, "POST", f"/repos/{OWNER}/{REPO}/git/blobs",
            json={"content": b64, "encoding": "base64"})
    if not r or r.status_code not in (200, 201):
        return path, None, (r.status_code if r else "no-resp")
    return path, r.json()["sha"], None


def put_big(s, path):
    """大文件用 Contents API 单独提交（blob 接口有体积上限）"""
    p = ROOT / path
    raw = p.read_bytes()
    url = f"/repos/{OWNER}/{REPO}/contents/" + path.replace("#", "%23")
    r = req(s, "GET", url)
    sha = r.json().get("sha") if r and r.status_code == 200 else None
    body = {"message": f"upload {path}",
            "content": base64.b64encode(raw).decode()}
    if sha:
        body["sha"] = sha
    r = req(s, "PUT", url, json=body)
    if r and r.status_code in (200, 201):
        return True, None
    return False, (r.status_code if r else "no-resp")


def main():
    files = list_files()
    total = sum((ROOT / f).stat().st_size for f in files)
    print(f"待推送 {len(files)} 个文件，{total/1048576:.1f} MB")
    print(f"目标 {OWNER}/{REPO}")

    s = sess()
    r = req(s, "GET", f"/repos/{OWNER}/{REPO}")
    if not r or r.status_code != 200:
        sys.exit(f"仓库不可访问: {r.status_code if r else 'no-resp'}")
    print("仓库可访问 ✓")

    # 空仓库无法直接建 blob（409），先用 Contents API 落一个种子文件建立初始提交
    seed = ".gitignore"
    seed_bytes = (ROOT / seed).read_bytes()
    r0 = req(s, "PUT", f"/repos/{OWNER}/{REPO}/contents/{seed}",
             json={"message": "init", "content": base64.b64encode(seed_bytes).decode()})
    if r0 and r0.status_code in (200, 201):
        parent_sha = r0.json()["commit"]["sha"]
        print(f"种子提交: {parent_sha[:12]}")
    else:
        print("种子提交失败:", r0.status_code if r0 else "no-resp",
              r0.text[:200] if r0 else "")
        parent_sha = None

    # 先把大文件用 Contents API 传上去（blob 接口有体积上限）
    big = [f for f in files if (ROOT / f).stat().st_size > BIG]
    if big:
        print(f"\n大文件 {len(big)} 个，走 Contents API：")
        for f in big:
            ok, err = put_big(s, f)
            print(f"  {'✓' if ok else '✗'} {f}  "
                  f"{(ROOT / f).stat().st_size/1048576:.1f}MB"
                  f"{'' if ok else '  ' + str(err)}", flush=True)

    # 并发创建 blob（跳过已由 Contents API 处理的大文件）
    small = [f for f in files if f not in big]
    blobs = {}
    errors = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(make_blob, s, f): f for f in small}
        done = 0
        for fu in as_completed(futs):
            done += 1
            path, sha, err = fu.result()
            if sha:
                blobs[path] = sha
            else:
                errors.append((path, err))
            if done % 25 == 0 or done == len(small):
                print(f"  blob {done}/{len(small)}  成功 {len(blobs)}", flush=True)

    if errors:
        print(f"\n{len(errors)} 个失败：")
        for p, e in errors[:10]:
            print("  ", p, e)
        if len(blobs) == 0:
            sys.exit("全部失败，中止")

    # 取当前 HEAD 的 tree 作为 base，避免把大文件从仓库里抹掉
    r = req(s, "GET", f"/repos/{OWNER}/{REPO}/git/refs/heads/main")
    head_sha = r.json()["object"]["sha"] if r and r.status_code == 200 else parent_sha
    r = req(s, "GET", f"/repos/{OWNER}/{REPO}/git/commits/{head_sha}")
    base_tree = r.json()["tree"]["sha"] if r and r.status_code == 200 else None

    # 找出远程有、本地没有的文件，显式删除
    deleted = []
    if base_tree:
        r = req(s, "GET", f"/repos/{OWNER}/{REPO}/git/trees/{base_tree}?recursive=1")
        if r and r.status_code == 200:
            remote = {e["path"] for e in r.json().get("tree", [])
                      if e["type"] == "blob"}
            local_set = set(files)
            deleted = sorted(remote - local_set)
            if deleted:
                print(f"\n远程多余 {len(deleted)} 个，将删除：")
                for d in deleted[:10]:
                    print("  -", d)

    # 建 tree
    tree = [{"path": p, "mode": "100644", "type": "blob", "sha": sh}
            for p, sh in blobs.items()]
    for d in deleted:
        tree.append({"path": d, "mode": "100644", "type": "blob", "sha": None})

    print(f"\n创建 tree（{len(blobs)} 个更新 + {len(deleted)} 个删除，base 保留大文件）…")
    payload = {"tree": tree}
    if base_tree:
        payload["base_tree"] = base_tree
    r = req(s, "POST", f"/repos/{OWNER}/{REPO}/git/trees", json=payload)
    if not r or r.status_code not in (200, 201):
        sys.exit(f"tree 失败: {r.status_code if r else 'no-resp'} {r.text[:200] if r else ''}")
    tree_sha = r.json()["sha"]
    print("  tree:", tree_sha)

    # 建 commit
    print("创建 commit…")
    r = req(s, "POST", f"/repos/{OWNER}/{REPO}/git/commits",
            json={"message": MESSAGE, "tree": tree_sha,
                  "parents": [head_sha] if head_sha else []})
    if not r or r.status_code not in (200, 201):
        sys.exit(f"commit 失败: {r.status_code if r else 'no-resp'} {r.text[:200] if r else ''}")
    commit_sha = r.json()["sha"]
    print("  commit:", commit_sha)

    # 更新 ref（种子提交已建立 main，这里直接覆盖）
    print("更新分支 main…")
    r = req(s, "PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/main",
            json={"sha": commit_sha, "force": True})
    if r and r.status_code in (200, 201):
        print("  分支已更新 ✓")
    else:
        r2 = req(s, "POST", f"/repos/{OWNER}/{REPO}/git/refs",
                 json={"ref": "refs/heads/main", "sha": commit_sha})
        print("  分支创建:", r2.status_code if r2 else "no-resp")

    print(f"\n完成 → https://github.com/{OWNER}/{REPO}")


if __name__ == "__main__":
    main()