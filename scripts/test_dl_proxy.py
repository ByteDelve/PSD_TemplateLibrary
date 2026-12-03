import sys
import time

import curl_cffi

sys.path.insert(0, "scripts")
from wc_uploads_probe import PROXY

url = ("https://github.com/ByteDelve/PSD_TemplateLibrary/releases/download/"
       "psd-v1/certificates-01.zip")

print("=== 代理可用性")
try:
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get("https://api.ipify.org", timeout=25)
    print("  代理 OK, 出口", r.text.strip())
    has_proxy = True
except Exception as e:
    print("  代理不可用", type(e).__name__)
    has_proxy = False

if has_proxy:
    print("\n=== 代理下载测试")
    for mb in [1, 4, 8]:
        n = int(mb * 1024 * 1024)
        s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
        t = time.time()
        try:
            r = s.get(url, timeout=180, headers={"Range": f"bytes=0-{n-1}"})
            print(f"  {mb:>2} MB -> {r.status_code}  "
                  f"{len(r.content)/1048576:>5.2f} MB  {time.time()-t:>5.1f}s")
        except Exception as e:
            print(f"  {mb:>2} MB -> ERR {type(e).__name__}  {time.time()-t:>5.1f}s")

print("\n=== 直连重试 10 次（1MB）")
ok = 0
for i in range(10):
    s = curl_cffi.Session(impersonate="chrome")
    try:
        r = s.get(url, timeout=30, headers={"Range": "bytes=0-1048575"})
        if r.status_code == 206:
            ok += 1
    except Exception:
        pass
    time.sleep(1)
print(f"  成功 {ok}/10")
