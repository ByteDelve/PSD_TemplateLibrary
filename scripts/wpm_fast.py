#!/usr/bin/env python3
"""
wpm_fast.py —— 并行版深度挖掘（6 线程）

每个 (站点, 关键词) 独立请求，6 线程并发，把 200 关键词的耗时压到 1/6。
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
ARCH = re.compile(r"\.(psd|zip|rar|7z)$", re.I)
_lock = threading.Lock()
HITS = {}
DOWN = {"ok": 0, "psd": 0, "bytes": 0}

SITES = [
    "https://mr-verify.net",
    "https://roposh.com",
    "https://datempl.cc",
    "https://mytempl.cc",
    "https://intempl.cc",
    "https://allpsdtemplates.com",
    "https://katempl.cc",
    "https://gotempl.cc",
    "https://pretempl.cc",
    "https://extempl.cc",
    "https://shotempl.cc",
    "https://idprolab.com",
    "https://quickedit.is",
    "https://documentsstudio.com",
    "https://oxtempl.cc",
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
nebraska nevada hampshire jersey mexico2 newyork carolina dakota ohio
oklahoma oregon pennsylvania rhode tennessee texas utah vermont virginia
washington wisconsin wyoming ontario quebec manitoba alberta saskatchewan
holo uv back front temp 1200 dpi perfected blank empty template overlay layer
passport licen driv idcard visa ssn birth death marriage diploma certificate
residence statement bill invoice card""".split()


def fetch(s, url, tries=2):
    for i in range(tries):
        try:
            return s.get(url, timeout=90)
        except Exception:
            time.sleep(2 + i * 2)
    return None


def scan(args):
    base, term = args
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    r = fetch(s, f"{base}/wp-json/wp/v2/media?search={term}&per_page=100")
    if not r or r.status_code != 200:
        return base, []
    try:
        items = r.json()
    except Exception:
        return base, []
    out = []
    for x in items:
        u = x.get("source_url") or ""
        if ARCH.search(u):
            out.append(u)
    return base, out


def download(task):
    base, url, sub, seen = task
    name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
    dest = sub / name
    if dest.exists() and dest.stat().st_size > 1000:
        with _lock:
            DOWN["ok"] += 1
        return
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    rr = fetch(s, url, tries=2)
    if not rr or rr.status_code != 200 or len(rr.content) < 500:
        return
    dest.write_bytes(rr.content)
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
    with _lock:
        DOWN["ok"] += 1
        DOWN["psd"] += cnt
        DOWN["bytes"] += len(rr.content)
        print(f"  ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:52]}", flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    seen = set()
    for mf in ["wpm_manifest.json"]:
        p = Path(mf)
        if p.exists():
            try:
                for urls in json.loads(p.read_text(encoding="utf-8")).values():
                    seen |= set(urls)
            except Exception:
                pass
    print(f"已下载过 {len(seen)} 个 URL，开始扫描 {len(SITES)} 站 × {len(TERMS)} 词", flush=True)

    tasks = [(b, t) for b in SITES for t in TERMS]
    print(f"共 {len(tasks)} 个扫描任务", flush=True)

    found = {}
    done = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(scan, t) for t in tasks]
        for f in as_completed(futs):
            done += 1
            base, urls = f.result()
            if urls:
                found.setdefault(base, set()).update(urls)
            if done % 100 == 0:
                tot = sum(len(v) for v in found.values())
                print(f"  扫描 {done}/{len(tasks)}  命中 {tot}", flush=True)

    total_new = 0
    for base, urls in found.items():
        new = urls - seen
        total_new += len(new)
        print(f"\n{base}: 命中 {len(urls)}，新的 {len(new)}", flush=True)
    print(f"\n共发现新 URL {total_new} 个", flush=True)

    # 下载
    dl_tasks = []
    for base, urls in found.items():
        new = urls - seen
        if not new:
            continue
        sub = OUT / re.sub(r"^https?://", "", base).replace(".", "_")
        sub.mkdir(exist_ok=True)
        for u in new:
            dl_tasks.append((base, u, sub, seen))

    print(f"开始下载 {len(dl_tasks)} 个文件", flush=True)
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(download, t) for t in dl_tasks]
        for _ in as_completed(futs):
            pass

    Path("wpm_manifest2.json").write_text(
        json.dumps({k: sorted(v) for k, v in found.items()},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n完成 ok={DOWN['ok']} PSD={DOWN['psd']} "
          f"{DOWN['bytes']//1048576}MB", flush=True)


if __name__ == "__main__":
    main()