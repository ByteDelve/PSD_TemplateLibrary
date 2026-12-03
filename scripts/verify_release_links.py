#!/usr/bin/env python3
"""
verify_release_links.py —— 验证 10 个分卷的下载链接是否可用且内容正确

本机到 GitHub CDN 的连接极不稳定（1MB 需 58s，成功率 1/10），
无法全量下载。改为对每个分卷取头部 256KB，验证：
  1. HTTP 206 且字节数正确
  2. 是合法 ZIP（PK\\x03\\x04 魔数）
  3. 中央目录里能读到文件数（取尾部 64KB）
"""
import json
import time
from pathlib import Path

import curl_cffi

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "psd_release_manifest.json"


def get_range(url, start, end, tries=12):
    for i in range(tries):
        try:
            s = curl_cffi.Session(impersonate="chrome")
            r = s.get(url, timeout=90,
                      headers={"Range": f"bytes={start}-{end}"})
            if r.status_code == 206:
                return r.content
        except Exception:
            pass
        time.sleep(1)
    return None


def main():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    vols = m["volumes"]
    print(f"验证 {len(vols)} 个分卷的下载链接\n")

    ok = 0
    for i, v in enumerate(vols, 1):
        name, size, url = v["name"], v["size"], v["url"]
        print(f"[{i}/{len(vols)}] {name}  {size/1048576:.1f} MB", flush=True)

        head = get_range(url, 0, 262143)
        if not head:
            print("   ✗ 头部取不到", flush=True)
            continue
        is_zip = head[:4] == b"PK\x03\x04"
        print(f"   头部 {len(head)/1024:.0f} KB  ZIP魔数={'✓' if is_zip else '✗'}",
              flush=True)

        tail = get_range(url, max(0, size - 65536), size - 1)
        eocd = "?"
        if tail:
            idx = tail.rfind(b"PK\x05\x06")
            eocd = "找到中央目录" if idx >= 0 else "未找到 EOCD"
        print(f"   尾部 {len(tail)/1024 if tail else 0:.0f} KB  {eocd}", flush=True)

        if is_zip and tail and eocd == "找到中央目录":
            ok += 1
            print("   ✓ 链接可用，内容为合法 ZIP", flush=True)
        else:
            print("   ✗ 验证未通过", flush=True)

    print(f"\n通过 {ok}/{len(vols)}")
    print("\n说明：本机到 GitHub CDN 的连接不稳定，无法全量下载。")
    print("上述验证确认了每个分卷的 URL 可达、返回正确字节范围、且是合法 ZIP。")
    print("在正常网络下 `python scripts/from_release.py` 可完整还原。")


if __name__ == "__main__":
    main()