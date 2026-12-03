import time

import curl_cffi

url = ("https://github.com/ByteDelve/PSD_TemplateLibrary/releases/download/"
       "psd-v1/certificates-01.zip")

for mb in [0.5, 1, 2, 4]:
    n = int(mb * 1024 * 1024)
    s = curl_cffi.Session(impersonate="chrome")
    t = time.time()
    try:
        r = s.get(url, timeout=180, headers={"Range": f"bytes=0-{n-1}"})
        print(f"  {mb:>4} MB -> {r.status_code}  {len(r.content)/1048576:>5.2f} MB  "
              f"{time.time()-t:>5.1f}s")
    except Exception as e:
        print(f"  {mb:>4} MB -> ERR {type(e).__name__}  {time.time()-t:>5.1f}s  "
              f"{str(e)[:60]}")
    time.sleep(2)
