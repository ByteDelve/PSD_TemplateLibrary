#!/usr/bin/env python3
"""
gh_pull.py —— 下载指定 GitHub 仓库里的 PSD/PDF/文档

用 Git Trees API 递归列出文件，再按 blob 拉取原始内容。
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

TARGETS = [
    ("freetemplatelabofficiel/Passport-and-ID-card-PSD-templates-for-all-countries", "main"),
    ("tgtal/Fake-Driver-License-PSD-Photoshop", "main"),
    ("tgtal/Editable-Passport-Template", "main"),
    ("psdtemplates/https-psdtemplatesone.blogspot.com-", "main"),
    ("juanjosepujols3/psd-imperium", "main"),
    ("SivalakshmiChaitanya/PSD_ID-Card", "main"),
]

WANT = (".psd", ".pdf", ".doc", ".docx", ".zip", ".ai", ".tif")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    s.headers.update({"Accept": "application/vnd.github+json",
                      "User-Agent": "Mozilla/5.0"})
    OUT.mkdir(exist_ok=True)
    manifest = {}

    for repo, branch in TARGETS:
        print(f"\n{'=' * 60}\n{repo}")
        r = s.get(f"{API}/repos/{repo}/git/trees/{branch}?recursive=1", timeout=60)
        if r.status_code != 200:
            print(f"  tree {r.status_code}")
            # 试 master
            r = s.get(f"{API}/repos/{repo}/git/trees/master?recursive=1", timeout=60)
            if r.status_code != 200:
                print("  master 也失败"); continue
        try:
            tree = r.json().get("tree", [])
        except Exception:
            print("  非 JSON"); continue

        files = [t for t in tree if t["type"] == "blob"
                 and any(t["path"].lower().endswith(w) for w in WANT)]
        print(f"  文件 {len(tree)} 个，目标 {len(files)} 个")
        if not files:
            # 列出前 20 个看结构
            for t in tree[:20]:
                print("    ", t["path"][:90])
            continue

        got = 0
        for f in files[:120]:
            path = f["path"]
            url = f"https://raw.githubusercontent.com/{repo}/{branch}/{path}"
            safe = re.sub(r"[^\w.\-]+", "_", path.replace("/", "__"))[:140]
            dest = OUT / repo.split("/")[1] / safe
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() and dest.stat().st_size > 1000:
                got += 1
                continue
            for attempt in range(3):
                try:
                    rr = s.get(url, timeout=300, allow_redirects=True)
                    if rr.status_code != 200 or len(rr.content) < 500:
                        raise RuntimeError(f"{rr.status_code}/{len(rr.content)}")
                    dest.write_bytes(rr.content)
                    got += 1
                    print(f"  ✓ {len(rr.content)//1024:>7}KB {path[:70]}")
                    break
                except Exception as e:
                    if attempt == 2:
                        print(f"  ✗ {path[:60]} {type(e).__name__}")
                    time.sleep(2)
            time.sleep(0.4)

        manifest[repo] = {"files": [f["path"] for f in files], "downloaded": got}
        print(f"  -> 下载 {got}/{len(files)}")

    Path("gh_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                        encoding="utf-8")


if __name__ == "__main__":
    main()