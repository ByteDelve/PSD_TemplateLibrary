import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get("https://datempl.cc/download/", timeout=60)
    h = r.text
    print("status", r.status_code, "len", len(h))
    m = re.search(r"<title>(.*?)</title>", h, re.S)
    print("title:", (m.group(1).strip() if m else "")[:70])

    links = sorted(set(re.findall(r'href="([^"]+)"', h)))
    print(f"\n链接 {len(links)} 个")
    files = [l for l in links if re.search(r"\.(zip|psd|rar|7z)$", l, re.I)]
    print(f"文件直链 {len(files)} 个")
    for f in files[:15]:
        print("   ", f[:110])

    dl = [l for l in links if "download" in l.lower()]
    print(f"\n下载相关 {len(dl)}")
    for d in dl[:15]:
        print("   ", d[:110])


if __name__ == "__main__":
    main()