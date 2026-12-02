#!/usr/bin/env python3
"""
gh_hunt.py —— GitHub 上找 PSD 证件模板仓库，直接下载

GitHub 的 PSD 模板仓库通常把 .psd 直接放在仓库里，
用 Contents API 递归拉取即可，无付费墙。
"""
import base64
import json
import re
import sys
import time
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
API = "https://api.github.com"
OUT = Path("./gh_pool")

QUERIES = [
    "passport psd", "driver license psd", "driving license psd",
    "id card psd", "identity card psd", "visa psd", "document template psd",
    "fake id psd", "kyc template", "bank statement psd",
    "birth certificate psd", "diploma psd", "ssn psd", "bill psd template",
]


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    s.headers.update({"Accept": "application/vnd.github+json",
                      "User-Agent": "Mozilla/5.0"})

    repos = {}
    for q in QUERIES:
        u = f"{API}/search/repositories?q={q.replace(' ', '+')}&per_page=50&sort=stars"
        try:
            r = s.get(u, timeout=45)
            if r.status_code != 200:
                print(f"  {q}: {r.status_code}"); time.sleep(4); continue
            j = r.json()
            print(f"  '{q}' -> {j.get('total_count')} 个仓库")
            for it in j.get("items", []):
                repos[it["full_name"]] = {"stars": it.get("stargazers_count", 0),
                                          "size": it.get("size", 0),
                                          "desc": (it.get("description") or "")[:80],
                                          "branch": it.get("default_branch", "main")}
        except Exception as e:
            print(f"  {q}: ERR {type(e).__name__}")
        time.sleep(4)   # 未认证 API 限速 10 次/分钟

    print(f"\n候选仓库 {len(repos)} 个")
    Path("gh_repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    for n, v in sorted(repos.items(), key=lambda x: -x[1]["stars"])[:25]:
        print(f"  ★{v['stars']:>5}  {n:52s} {v['desc']}")


if __name__ == "__main__":
    main()