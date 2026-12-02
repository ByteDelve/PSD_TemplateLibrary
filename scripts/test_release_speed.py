import os
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

print("=== 1) 创建测试 release")
r = s.post(f"https://api.github.com/repos/{OWNER}/{REPO}/releases", json={
    "tag_name": "psd-v1",
    "name": "PSD 素材 v1",
    "body": "552 个 PSD 模板源文件（8 GB），按分类分卷打包。",
    "draft": True,
}, timeout=60)
print("  ", r.status_code)
if r.status_code not in (200, 201):
    print("  ", r.text[:300])
    raise SystemExit(1)
rel = r.json()
upload_url = rel["upload_url"].split("{")[0]
print("  id:", rel["id"])
print("  upload_url:", upload_url[:80])

print("\n=== 2) 上传测速（取一个 ~50MB 的 PSD）")
import pathlib
cands = sorted(pathlib.Path("PSD").rglob("*.psd"),
               key=lambda p: abs(p.stat().st_size - 50 * 1048576))
test = cands[0]
size = test.stat().st_size
print(f"  文件: {test.name}  {size/1048576:.1f} MB")

t0 = time.time()
with open(test, "rb") as f:
    data = f.read()
r = s.post(f"{upload_url}?name=_speedtest.bin",
           data=data,
           headers={"Content-Type": "application/octet-stream"},
           timeout=900)
dt = time.time() - t0
print(f"  上传: {r.status_code}  {dt:.1f}s  "
      f"{size/1048576/dt:.2f} MB/s")

if r.status_code in (200, 201):
    aid = r.json()["id"]
    # 测下载
    t0 = time.time()
    rr = s.get(r.json()["browser_download_url"], timeout=900)
    dt2 = time.time() - t0
    print(f"  下载: {rr.status_code}  {dt2:.1f}s  "
          f"{len(rr.content)/1048576/dt2:.2f} MB/s")
    # 删掉测试资产
    s.delete(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/assets/{aid}",
             timeout=60)
    print("  测试资产已删除")

print("\n预估 8.2 GB 上传耗时：")
print(f"  按 {size/1048576/dt:.2f} MB/s → "
      f"{8200/(size/1048576/dt)/60:.0f} 分钟")
