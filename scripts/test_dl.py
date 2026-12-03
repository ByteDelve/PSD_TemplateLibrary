import curl_cffi

url = ("https://github.com/ByteDelve/PSD_TemplateLibrary/releases/download/"
       "psd-v1/certificates-01.zip")

print("=== 测 1: stream 带 http_version")
try:
    s = curl_cffi.Session(impersonate="chrome")
    with s.stream("GET", url, timeout=60, http_version="v1.1") as r:
        print("  ok", r.status_code)
except Exception as e:
    print(f"  ERR {type(e).__name__}: {str(e)[:120]}")

print("\n=== 测 2: Session 上设 http_version")
try:
    s = curl_cffi.Session(impersonate="chrome", http_version="v1.1")
    with s.stream("GET", url, timeout=60) as r:
        print("  ok", r.status_code, r.headers.get("content-length"))
except Exception as e:
    print(f"  ERR {type(e).__name__}: {str(e)[:120]}")

print("\n=== 测 3: 普通 get 看默认版本")
try:
    s = curl_cffi.Session(impersonate="chrome")
    r = s.get(url, timeout=120, stream=True) if False else None
    r = s.get(url, timeout=120, headers={"Range": "bytes=0-1023"})
    print("  status", r.status_code, "len", len(r.content),
          "accept-ranges", r.headers.get("accept-ranges"))
except Exception as e:
    print(f"  ERR {type(e).__name__}: {str(e)[:120]}")
