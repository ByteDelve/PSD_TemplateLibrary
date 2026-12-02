import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://passportpsds.com"


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    targets = [
        "/product/uk-passport-psd-template/index.html",
        "/product/new-york-driver-license-psd-template/index.html",
    ]
    for t in targets:
        u = BASE + t
        print(f"\n=== {t}")
        r = s.get(u, timeout=60)
        print(f"  {r.status_code} len={len(r.text)}")
        h = r.text

        for kw in ["download", r"\.zip", r"\.psd", "dropbox", "mega", "mediafire",
                   "lanzou", "baidu", "paypal", "price", "cart"]:
            n = len(re.findall(kw, h, re.I))
            if n:
                print(f"  '{kw}' -> {n}")

        # 所有链接
        links = sorted(set(re.findall(r'href="([^"]+)"', h)))
        files = [l for l in links if re.search(r"\.(zip|psd|rar|7z)$", l, re.I)]
        print(f"  文件直链 {len(files)}")
        for f in files[:6]:
            print("     ★", f[:110])

        dl = [l for l in links if "download" in l.lower()]
        print(f"  download 链接 {len(dl)}")
        for d in dl[:6]:
            print("     ", d[:110])

        # 价格与购买
        for m in re.finditer(r"\$\s?\d+", h):
            print("  价格:", m.group(0))
            break

        # js 引用
        js = sorted(set(re.findall(r'src="([^"]*\.js[^"]*)"', h)))
        print(f"  js {len(js)}")
        for j in js[:5]:
            print("     ", j[:90])


if __name__ == "__main__":
    main()