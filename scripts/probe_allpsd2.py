import json
import re
import sys

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
BASE = "https://allpsdtemplates.com"


def main():
    cat = json.loads(open("allpsd_catalog.json").read())
    prod = next(x for x in cat if "passport" in x["name"].lower())
    pid = prod["id"]
    print("目标:", pid, prod["name"][:60], prod["price"])

    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")

    print("\n### A. download_free_product 参数")
    for q in [f"?download_free_product={pid}", f"?download={pid}",
              f"?download_file={pid}"]:
        try:
            r = s.get(BASE + "/" + q, timeout=45, allow_redirects=False)
            loc = r.headers.get("location") or ""
            print(f"  {q[:38]:40s} -> {r.status_code} {loc[:70]}")
        except Exception as e:
            print(f"  {q[:38]:40s} -> ERR {type(e).__name__}")
    time_mod = __import__("time"); time_mod.sleep(1)

    print("\n### B. 产品页结构")
    r = s.get(prod["permalink"], timeout=60)
    h = r.text
    print(f"  {r.status_code} len={len(h)}")
    for kw in ["download", r"\.psd", r"\.zip", "dropbox", "add-to-cart",
               "preview", "sample", "demo"]:
        n = len(re.findall(kw, h, re.I))
        print(f"  '{kw}' -> {n}")

    print("\n### C. 图片资源（可能是高清预览）")
    imgs = sorted(set(re.findall(r'src="([^"]*wp-content/uploads/[^"]+\.(?:jpg|png|webp))"', h)))
    for i in imgs[:6]:
        print("   ", i[:120])

    print("\n### D. 检查是否有 sample/demo 下载")
    for kw in ["sample", "demo", "free"]:
        for m in re.finditer(kw, h, re.I):
            seg = re.sub(r"\s+", " ", h[max(0, m.start() - 90):m.start() + 130])
            print(f"  [{kw}] {seg[:200]}")
            break


if __name__ == "__main__":
    main()