#!/usr/bin/env python3
"""ripro_actions.py —— 从 RiPro 主题 JS 里挖出所有 AJAX action"""
import re
import sys
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    targets = [
        "https://www.psdstencil.cc/wp-content/themes/ripro-v5/assets/js/main.min.js?ver=10.2",
    ]
    # 另抓页面里的 PSDService 完整配置
    r = s.get("https://www.psdstencil.cc/1033.html", timeout=40)
    m = re.search(r"var PSDService = (\{.*?\});", r.text, re.S)
    if m:
        print("[PSDService]", m.group(1)[:600])

    for url in targets:
        try:
            j = s.get(url, timeout=40)
            t = j.text
            Path("ripro_main.js").write_text(t, encoding="utf-8")
            acts = sorted(set(re.findall(r'action["\']?\s*[:=]\s*["\']([a-z_]{4,50})["\']', t)))
            print(f"\n{url.split('/')[-1]} len={len(t)}")
            print("actions:", acts[:40])
            for key in ["pay_post", "download", "get_post", "zb_", "check_pay"]:
                for mm in re.finditer(key, t, re.I):
                    seg = re.sub(r"\s+", " ", t[max(0, mm.start() - 60):mm.start() + 120])
                    print(f"  [{key}] {seg[:200]}")
                    break
        except Exception as e:
            print("ERR", url, type(e).__name__)


if __name__ == "__main__":
    main()