import os
import time

import curl_cffi

tok = os.environ["GH_TOKEN"]
OWNER, REPO = "ByteDelve", "PSD_TemplateLibrary"
RID = 466961003

s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

r = s.get(f"https://api.github.com/repos/{OWNER}/{REPO}/releases/{RID}"
          "/assets?per_page=100", timeout=60)
data = r.json()
if isinstance(data, dict):
    print("返回不是列表:", str(data)[:200])
    raise SystemExit(1)

assets = {a["name"]: a for a in data}
a = assets["certificates-01.zip"]
print("asset:", a["name"], f"{a['size']/1048576:.1f} MB", "id:", a["id"])

api_url = (f"https://api.github.com/repos/{OWNER}/{REPO}"
           f"/releases/assets/{a['id']}")


def attempt(mb, n=2):
    size = int(mb * 1024 * 1024)
    for i in range(n):
        s2 = curl_cffi.Session(impersonate="chrome")
        s2.headers.update({"Authorization": "Bearer " + tok,
                           "Accept": "application/octet-stream",
                           "User-Agent": "psd"})
        t = time.time()
        try:
            rr = s2.get(api_url, timeout=180,
                        headers={"Range": f"bytes=0-{size-1}"},
                        allow_redirects=True)
            print(f"  {mb}MB #{i+1}: {rr.status_code} "
                  f"{len(rr.content)/1048576:.2f} MB  {time.time()-t:.1f}s")
        except Exception as e:
            print(f"  {mb}MB #{i+1}: ERR {type(e).__name__}  {time.time()-t:.1f}s")
        time.sleep(1)


print("\n=== API 端点 + octet-stream")
attempt(1, 3)
attempt(8, 2)
