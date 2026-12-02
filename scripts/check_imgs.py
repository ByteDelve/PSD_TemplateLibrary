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

    for prod in cat[:3]:
        print(f"\n=== {prod['name'][:50]}")
        r = s.get(prod["permalink"], timeout=60)
        h = r.text
        # WooCommerce 产品图通常在 og:image 或 woocommerce-product-gallery
        imgs = []
        m = re.search(r'<meta property="og:image" content="([^"]+)"', h)
        if m:
            imgs.append(m.group(1))
        imgs += re.findall(r'data-large_image="([^"]+)"', h)
        imgs += re.findall(r'src="([^"]+wp-content/uploads/[^"]+)"', h)
        seen = set()
        for u in imgs:
            if u in seen:
                continue
            seen.add(u)
            try:
                rr = s.get(u, timeout=120)
                if rr.status_code != 200:
                    continue
                im = Image.open(io.BytesIO(rr.content))
                print(f"  {im.size[0]}x{im.size[1]} {len(rr.content)//1024:>5}KB "
                      f"{u.split('/')[-1][:46]}")
            except Exception as e:
                print(f"  ERR {type(e).__name__} {u.split('/')[-1][:40]}")
            if len(seen) >= 4:
                break


if __name__ == "__main__":
    main()