#!/usr/bin/env python3
"""dump_psdstencil.py —— 抓 psdstencil.cc 的 PSD 文件地址"""
import json
import re
import sys
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.psdstencil.cc/1033.html"
    r = s.get(url, timeout=45)
    h = r.text
    print("status:", r.status_code, "len:", len(h))

    # 所有 psd / zip / rar / 7z 链接
    pats = [
        r'https?://[^\s"\'<>]+\.psd',
        r'https?://[^\s"\'<>]+\.(?:zip|rar|7z)',
        r'/[^\s"\'<>]+\.psd',
    ]
    found = []
    for p in pats:
        found += re.findall(p, h, re.I)
    found = sorted(set(found))
    print(f"\n文件链接 {len(found)} 条：")
    for f in found[:40]:
        print("   ", f[:130])

    # download 按钮上下文
    for m in re.finditer(r'(?i)download', h):
        s0 = max(0, m.start() - 300)
        ctx = re.sub(r"\s+", " ", h[s0:m.start() + 400])
        print("\n[download ctx]", ctx[:600])
        break

    # 附件页
    att = re.findall(r'(?i)href="([^"]*(?:attachment|download|file)[^"]*)"', h)
    print("\n可能附件/下载链接：", sorted(set(att))[:15])

    Path("psdstencil_item.html").write_text(h, encoding="utf-8")


if __name__ == "__main__":
    main()