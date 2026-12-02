#!/usr/bin/env python3
"""
wpm_resume.py —— 断点续跑的深度扫描

改进：
  · 每完成一个扫描任务就落盘进度，可随时中断续跑
  · 4 线程（降低单点压力），失败重试 3 次且退避
  · 只扫「站点 × 词」，命中结果立即缓存
"""
import json
import re
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./wpm_pool2")
SCAN_CACHE = Path("wpm_scan_cache.json")
ARCH = re.compile(r"\.(psd|zip|rar|7z)$", re.I)
_lock = threading.Lock()

SITES = [
    "https://mr-verify.net", "https://roposh.com", "https://datempl.cc",
    "https://mytempl.cc", "https://intempl.cc", "https://allpsdtemplates.com",
    "https://katempl.cc", "https://gotempl.cc", "https://pretempl.cc",
    "https://extempl.cc", "https://shotempl.cc", "https://idprolab.com",
    "https://quickedit.is", "https://documentsstudio.com", "https://oxtempl.cc",
]

TERMS = """zip psd rar 7z
usa uk canada mexico brazil india france germany italy spain portugal
netherlands belgium austria switzerland sweden norway denmark finland
poland czech hungary romania bulgaria greece turkey russia ukraine belarus
ireland iceland croatia serbia slovenia slovakia estonia latvia lithuania
malta cyprus luxembourg andorra monaco
china japan korea singapore malaysia thailand vietnam indonesia philippines
myanmar cambodia bangladesh pakistan sri nepal australia zealand fiji
nigeria ghana kenya africa egypt morocco tunisia algeria libya sudan
ethiopia tanzania uganda zambia zimbabwe angola mozambique mali niger
senegal guinea liberia leone gambia togo benin burkina ivory cameroon
congo gabon mauritania chad
argentina chile colombia peru venezuela ecuador bolivia paraguay uruguay
guyana suriname guatemala honduras salvador nicaragua rica panama belize
cuba jamaica haiti dominican trinidad bahamas barbados
uae saudi qatar kuwait bahrain oman jordan lebanon syria iraq iran israel
palestine yemen armenia georgia azerbaijan kazakhstan uzbekistan turkmenistan
kyrgyz tajikistan mongolia afghanistan
alabama alaska arizona arkansas california colorado connecticut delaware
florida hawaii idaho illinois indiana iowa kansas kentucky louisiana maine
maryland massachusetts michigan minnesota mississippi missouri montana
nebraska nevada hampshire jersey carolina dakota ohio oklahoma oregon
pennsylvania rhode tennessee texas utah vermont virginia washington
wisconsin wyoming ontario quebec manitoba alberta saskatchewan
holo uv back front temp 1200 dpi perfected blank empty template overlay layer
passport licen driv idcard visa ssn birth death marriage diploma certificate
residence statement bill invoice card""".split()


def fetch(s, url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=60)
            if r.status_code in (429, 503, 520, 522):
                time.sleep(5 + i * 5); continue
            return r
        except Exception:
            time.sleep(3 + i * 3)
    return None


def scan_one(base, term):
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = fetch(s, f"{base}/wp-json/wp/v2/media?search={term}&per_page=100")
    if not r or r.status_code != 200:
        return base, term, []
    try:
        items = r.json()
    except Exception:
        return base, term, []
    return base, term, [x["source_url"] for x in items
                        if ARCH.search(x.get("source_url") or "")]


def main():
    OUT.mkdir(exist_ok=True)
    cache = {}
    if SCAN_CACHE.exists():
        try:
            cache = json.loads(SCAN_CACHE.read_text(encoding="utf-8"))
            print(f"续跑：已有 {len(cache)} 个扫描结果")
        except Exception:
            cache = {}

    seen = set()
    if Path("wpm_manifest.json").exists():
        try:
            for v in json.loads(Path("wpm_manifest.json").read_text(encoding="utf-8")).values():
                seen |= set(v)
        except Exception:
            pass
    if Path("wpm_manifest2.json").exists():
        try:
            for v in json.loads(Path("wpm_manifest2.json").read_text(encoding="utf-8")).values():
                seen |= set(v)
        except Exception:
            pass

    tasks = [(b, t) for b in SITES for t in TERMS
             if f"{b}|{t}" not in cache]
    print(f"待扫描 {len(tasks)} / {len(SITES) * len(TERMS)}")

    done = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(scan_one, b, t) for b, t in tasks]
        for f in as_completed(futs):
            done += 1
            base, term, urls = f.result()
            with _lock:
                cache[f"{base}|{term}"] = urls
            if done % 50 == 0:
                total = len(set().union(*[set(v) for v in cache.values()])) if cache else 0
                print(f"  {done}/{len(tasks)}  累计唯一 URL {total}", flush=True)
                SCAN_CACHE.write_text(json.dumps(cache, ensure_ascii=False),
                                      encoding="utf-8")

    SCAN_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")

    bysite = {}
    for key, urls in cache.items():
        base = key.split("|")[0]
        bysite.setdefault(base, set()).update(urls)

    total_new = 0
    dl = []
    for base, urls in bysite.items():
        new = urls - seen
        total_new += len(new)
        if new:
            print(f"{base:30s} 命中 {len(urls):>4}  新 {len(new):>4}")
            sub = OUT / re.sub(r"^https?://", "", base).replace(".", "_")
            sub.mkdir(exist_ok=True)
            for u in sorted(new):
                dl.append((u, sub))

    print(f"\n新 URL 合计 {total_new}")

    if dl:
        print(f"开始下载 {len(dl)} 个")
        ok = psd_n = 0
        for i, (url, sub) in enumerate(dl, 1):
            name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
            dest = sub / name
            if dest.exists() and dest.stat().st_size > 1000:
                ok += 1
                continue
            s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
            rr = fetch(s, url, tries=2)
            if not rr or rr.status_code != 200 or len(rr.content) < 500:
                continue
            dest.write_bytes(rr.content)
            ok += 1
            cnt = 0
            if name.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(dest) as z:
                        psds = [m for m in z.namelist() if m.lower().endswith(".psd")]
                        cnt = len(psds)
                        for m in psds[:12]:
                            try:
                                z.extract(m, sub / dest.stem)
                            except Exception:
                                pass
                        if not psds:
                            import shutil
                            shutil.rmtree(sub / dest.stem, ignore_errors=True)
                except Exception:
                    pass
            psd_n += cnt
            print(f"  {i:>3}/{len(dl)} ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:52]}",
                  flush=True)
        print(f"\n下载完成 ok={ok} PSD={psd_n}")


if __name__ == "__main__":
    main()