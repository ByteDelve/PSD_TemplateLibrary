#!/usr/bin/env python3
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main(url="https://www.psdstencil.cc/"):
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = s.get(url, timeout=45)
    h = r.text
    open("psdstencil_home.html", "w", encoding="utf-8").write(h)
    m = re.search(r"<title>(.*?)</title>", h, re.S)
    print("status:", r.status_code, "len:", len(h))
    print("title:", (m.group(1).strip() if m else "?")[:100])
    links = sorted(set(re.findall(r'href="([^"]+)"', h)))
    print(f"links: {len(links)}")
    for l in links[:60]:
        print("   ", l)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "https://www.psdstencil.cc/")