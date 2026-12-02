import io
import json
import re

import curl_cffi
from PIL import Image

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://allpsdtemplates.com"


def main():
    cat = json.loads(open("allpsd_catalog.json").read())
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    prod = cat[0]
    r = s.get(prod["permalink"], timeout=60)
    h = r.text
    m = re.search(r'<meta property="og:image" content="([^"]+)"', h)
    raw = m.group(1)
    print("原始 URL:", raw)

    # 去掉 fit 参数
    base_url = raw.split("?")[0]
    variants = [
        base_url,
        base_url.rsplit("-", 1)[0] + ".jpg",
        base_url.replace("-1000x1000", ""),
    ]
    seen = set()
    for u in variants:
        if u in seen:
            continue
        seen.add(u)
        try:
            rr = s.get(u, timeout=120)
            if rr.status_code != 200:
                print(f"  {rr.status_code}  {u.split('/')[-1][:50]}")
                continue
            im = Image.open(io.BytesIO(rr.content))
            print(f"  {im.size[0]}x{im.size[1]}  {len(rr.content)//1024}KB  {u.split('/')[-1][:50]}")
        except Exception as e:
            print(f"  ERR {type(e).__name__} {u.split('/')[-1][:40]}")

    # 也试 srcset 里的最大尺寸
    m2 = re.findall(r'(https://[^"\s]+?\.jpg)', h)
    big = sorted(set(m2), key=len, reverse=True)[:3]
    print("\nsrcset 候选:")
    for u in big:
        print("  ", u[:110])


if __name__ == "__main__":
    main()