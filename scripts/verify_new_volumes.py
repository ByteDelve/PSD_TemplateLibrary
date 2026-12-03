import json
import time
from pathlib import Path

import curl_cffi

m = json.loads(Path("psd_release_manifest.json").read_text(encoding="utf-8"))
new = [v for v in m["volumes"]
       if v["name"].startswith(("mv-docs", "kyc-assets", "fonts"))]

for v in new:
    ok = False
    for attempt in range(8):
        try:
            s = curl_cffi.Session(impersonate="chrome")
            r = s.get(v["url"], timeout=60,
                      headers={"Range": "bytes=0-131071"})
            if r.status_code == 206:
                is_zip = r.content[:4] == b"PK\x03\x04"
                print(f"  OK   {v['name']:26s} "
                      f"head={len(r.content)//1024}KB ZIP={is_zip}")
                ok = True
                break
        except Exception:
            pass
        time.sleep(2)
    if not ok:
        print(f"  FAIL {v['name']}")
