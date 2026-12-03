import time

import curl_cffi

url = ("https://github.com/ByteDelve/PSD_TemplateLibrary/releases/download/"
       "psd-v1/certificates-new-01.zip")

print("测试 1MB 分块，连续 10 次：")
ok = 0
t_total = 0
for i in range(10):
    s = curl_cffi.Session(impersonate="chrome")
    t = time.time()
    try:
        r = s.get(url, timeout=60, headers={"Range": "bytes=0-1048575"})
        dt = time.time() - t
        t_total += dt
        if r.status_code == 206 and len(r.content) == 1048576:
            ok += 1
            print(f"  {i+1}: OK  {dt:.1f}s  {1/dt:.2f} MB/s")
        else:
            print(f"  {i+1}: {r.status_code} len={len(r.content)}  {dt:.1f}s")
    except Exception as e:
        dt = time.time() - t
        t_total += dt
        print(f"  {i+1}: ERR {type(e).__name__}  {dt:.1f}s")
    time.sleep(1)

print(f"\n成功 {ok}/10")
if ok:
    print(f"按 1MB 块估算：102MB 需 ~{102/ok*10/60*1:.0f} 分钟（含失败重试）")
