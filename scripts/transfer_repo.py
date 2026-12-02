import json
import os
import sys
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
SRC = "Angel-Gril/PSD_TemplateLibrary"
TARGET_ORG = sys.argv[1] if len(sys.argv) > 1 else "ByteDelve"

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

print(f"转移 {SRC} → {TARGET_ORG}\n")

r = s.post(f"https://api.github.com/repos/{SRC}/transfer",
           json={"new_owner": TARGET_ORG}, timeout=180)
print("transfer ->", r.status_code)
try:
    j = r.json()
    if r.status_code in (200, 202):
        print("  新地址:", j.get("html_url"))
        if j.get("message"):
            print("  提示:", j.get("message"))
    else:
        print("  ", json.dumps(j, ensure_ascii=False)[:300])
except Exception:
    print("  ", r.text[:200])

# 轮询确认
for i in range(10):
    time.sleep(4)
    r2 = s.get(f"https://api.github.com/repos/{TARGET_ORG}/PSD_TemplateLibrary",
               timeout=60)
    if r2.status_code == 200:
        j2 = r2.json()
        print(f"\n确认：{j2['full_name']}  private={j2['private']}  "
              f"default={j2['default_branch']}")
        break
    else:
        print(f"  等待 {i+1}/10  ({r2.status_code})")
else:
    print("\n未确认到转移结果，请稍后手动检查")
