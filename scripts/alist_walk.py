#!/usr/bin/env python3
"""
alist_walk.py —— 遍历 AList V3 文件列表（psdstencil 的网盘子域）

AList 公开 API：
  POST /api/fs/list  {path, password, page, per_page, refresh}
  POST /api/fs/get   {path, password}
  GET  /d/<path>     直接下载

用法：
  python alist_walk.py                       # 从 / 开始递归，输出 inventory.json
  python alist_walk.py --path "/商城模版"     # 只看某个目录
  python alist_walk.py --download --only psd # 把 psd 全下下来
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://pan.psdstencil.cc"


def make_session():
    return curl_cffi.Session(proxy=PROXY, impersonate="chrome")


def fs_list(s, path="/", per_page=200):
    try:
        r = s.post(f"{BASE}/api/fs/list",
                   json={"path": path, "password": "", "page": 1,
                         "per_page": per_page, "refresh": False},
                   timeout=45)
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}"
        j = r.json()
        if j.get("code") != 200:
            return None, j.get("message", "api error")
        return j["data"], None
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:80]}"


def walk(s, path="/", depth=0, acc=None, maxdepth=6):
    if acc is None:
        acc = {"dirs": [], "files": []}
    data, err = fs_list(s, path)
    if err:
        print("  " * depth + f"[!] {path} -> {err}")
        return acc
    if not data:
        return acc
    for item in data.get("content") or []:
        full = (path.rstrip("/") + "/" + item["name"])
        if item.get("is_dir"):
            acc["dirs"].append(full)
            print("  " * depth + "📁 " + item["name"])
            if depth < maxdepth:
                walk(s, full, depth + 1, acc, maxdepth)
                time.sleep(0.15)
        else:
            acc["files"].append({"path": full, "name": item["name"],
                                 "size": item.get("size", 0)})
            print("  " * depth + f"   {item['name']}  {item.get('size', 0)//1024}KB")
    return acc


def download(s, path, dest_dir):
    url = f"{BASE}/d/{quote(path.lstrip('/'))}"
    dest = dest_dir / os.path.basename(path)
    if dest.exists() and dest.stat().st_size > 1000:
        return dest.stat().st_size
    for i in range(3):
        try:
            r = s.get(url, timeout=300, allow_redirects=True)
            if r.status_code >= 400:
                raise RuntimeError(f"HTTP {r.status_code}")
            dest.write_bytes(r.content)
            return len(r.content)
        except Exception as e:
            if i == 2:
                raise
            time.sleep(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="/")
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--only", default="", help="只下载该扩展名")
    ap.add_argument("--maxdepth", type=int, default=6)
    args = ap.parse_args()

    s = make_session()
    print(f"[1] 列目录 {args.path}")
    acc = walk(s, args.path, maxdepth=args.maxdepth)
    print(f"\n目录 {len(acc['dirs'])} 个，文件 {len(acc['files'])} 个")

    Path("alist_inventory.json").write_text(
        json.dumps(acc, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已写入 alist_inventory.json")

    if not acc["files"]:
        return
    big = sorted(acc["files"], key=lambda x: -x["size"])[:10]
    print("\n最大的 10 个文件：")
    for f in big:
        print(f"  {f['size']//1024:>8} KB  {f['path'][:100]}")

    if args.download:
        out = Path("./alist_dl")
        out.mkdir(exist_ok=True)
        todo = acc["files"]
        if args.only:
            todo = [f for f in todo if f["name"].lower().endswith("." + args.only.lower())]
        print(f"\n[2] 下载 {len(todo)} 个文件")
        ok = fail = 0
        for f in todo:
            try:
                sz = download(s, f["path"], out)
                ok += 1
                print(f"  OK {sz//1024:>7}KB  {f['name'][:70]}")
            except Exception as e:
                fail += 1
                print(f"  FAIL {type(e).__name__} {f['name'][:60]}")
        print(f"\n完成 ok={ok} fail={fail} -> {out}")


if __name__ == "__main__":
    main()