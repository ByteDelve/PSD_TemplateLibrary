import json
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://passportpsds.com"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    s.headers.update({"Referer": BASE + "/", "X-Requested-With": "XMLHttpRequest"})

    print("### 1. 产品页里找 product id")
    r = s.get(BASE + "/product/uk-passport-psd-template/index.html", timeout=60)
    h = r.text
    ids = sorted(set(re.findall(r'data-id="(\d+)"|product_id["\s:=]+(\d+)', h)))
    print("  ids:", ids[:6])
    # 找 add-to-cart 按钮
    for m in re.finditer(r'(?i)add.?to.?cart', h):
        seg = re.sub(r"\s+", " ", h[max(0, m.start() - 160):m.start() + 200])
        print("  ctx:", seg[:320])
        break

    print("\n### 2. 试 add-tocart")
    for pid in (ids[0] if ids else ["1"]):
        for payload in [{"id": pid}, {"product_id": pid}, {"p": pid}]:
            try:
                r = s.post(BASE + "/ajax/add-tocart.php", data=payload, timeout=45)
                print(f"  {payload} -> {r.status_code} {r.text[:180].replace(chr(10),' ')}")
            except Exception as e:
                print(f"  {payload} -> ERR {type(e).__name__}")

    print("\n### 3. load-cart")
    try:
        r = s.get(BASE + "/ajax/load-cart.php", timeout=45)
        print(f"  {r.status_code} len={len(r.text)}")
        print("  ", r.text[:300].replace("\n", " "))
    except Exception as e:
        print("  ERR", type(e).__name__)

    print("\n### 4. 搜索接口")
    for q in ["passport", "license"]:
        try:
            r = s.get(BASE + f"/ajax/search.php?q={q}", timeout=45)
            print(f"  q={q}: {r.status_code} len={len(r.text)} {r.text[:120]}")
        except Exception as e:
            print(f"  q={q}: ERR {type(e).__name__}")


if __name__ == "__main__":
    main()