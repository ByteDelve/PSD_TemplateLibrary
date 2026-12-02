#!/usr/bin/env python3
"""
wpm_deep.py —— 扩展关键词深度挖媒体库

第一轮只用 15 个泛用词；这轮加国家名/州名/图层词，覆盖更广。
对每个站、每个词跑 ?search=XX&per_page=100，按 source_url 去重。
"""
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import curl_cffi

PROXY = ("socks5h://06H2R56MEIQUBCGTIHKTJIET280DBTRU9Q2LQ5IIV7NK21PLUNJJU27EDS"
         ":x@crisp.bringyour.com:7171")
OUT = Path("./wpm_pool2")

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
]

TERMS = [
    # 基础格式
    "zip", "psd", "rar", "7z",
    # 国家（欧美）
    "usa", "uk", "canada", "mexico", "brazil", "india", "france", "germany",
    "italy", "spain", "portugal", "netherlands", "belgium", "austria",
    "switzerland", "sweden", "norway", "denmark", "finland", "poland",
    "czech", "hungary", "romania", "bulgaria", "greece", "turkey", "russia",
    "ukraine", "belarus", "ireland", "iceland", "croatia", "serbia",
    "slovenia", "slovakia", "estonia", "latvia", "lithuania", "malta",
    "cyprus", "luxembourg", "andorra", "monaco", "san-marino",
    # 国家（亚非拉）
    "china", "japan", "korea", "singapore", "malaysia", "thailand",
    "vietnam", "indonesia", "philippines", "myanmar", "cambodia",
    "bangladesh", "pakistan", "sri-lanka", "nepal", "australia",
    "new-zealand", "fiji", "nigeria", "ghana", "kenya", "south-africa",
    "egypt", "morocco", "tunisia", "algeria", "libya", "sudan",
    "ethiopia", "tanzania", "uganda", "zambia", "zimbabwe", "angola",
    "moazmbique", "mali", "niger", "senegal", "guinea", "liberia",
    "sierra-leone", "gambia", "togo", "benin", "burkina", "ivory",
    "cameroon", "congo", "gabon", "mauritania", "chad",
    "argentina", "chile", "colombia", "peru", "venezuela", "ecuador",
    "bolivia", "paraguay", "uruguay", "guyana", "suriname",
    "guatemala", "honduras", "salvador", "nicaragua", "costa-rica",
    "panama", "belize", "cuba", "jamaica", "haiti", "dominican",
    "trinidad", "bahamas", "barbados",
    # 中东
    "uae", "saudi", "qatar", "kuwait", "bahrain", "oman", "jordan",
    "lebanon", "syria", "iraq", "iran", "israel", "palestine", "yemen",
    "armenia", "georgia", "azerbaijan", "kazakhstan", "uzbekistan",
    "turkmenistan", "kyrgyz", "tajikistan", "mongolia", "afghanistan",
    # 美国州
    "alabama", "alaska", "arizona", "arkansas", "california", "colorado",
    "connecticut", "delaware", "florida", "georgia-state", "hawaii",
    "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky",
    "louisiana", "maine", "maryland", "massachusetts", "michigan",
    "minnesota", "mississippi", "missouri", "montana", "nebraska",
    "nevada", "new-hampshire", "new-jersey", "new-mexico", "new-york",
    "north-carolina", "north-dakota", "ohio", "oklahoma", "oregon",
    "pennsylvania", "rhode-island", "south-carolina", "south-dakota",
    "tennessee", "texas", "utah", "vermont", "virginia", "washington",
    "west-virginia", "wisconsin", "wyoming", "ontario", "quebec",
    "manitoba", "alberta", "saskatchewan", "columbia",
    # 图层词
    "holo", "uv", "back", "front", "temp", "1200", "dpi", "perfected",
    "blank", "empty", "template", "overlay", "layer",
    # 证件类型
    "passport", "licen", "driv", "id-card", "visa", "ssn", "birth",
    "death", "marriage", "diploma", "certificate", "residence",
    "statement", "bill", "invoice", "card",
]

ARCH = re.compile(r"\.(psd|zip|rar|7z)$", re.I)


def get(s, url, tries=3):
    for i in range(tries):
        try:
            return s.get(url, timeout=90)
        except Exception:
            time.sleep(3 + i * 2)
    return None


def main():
    s = curl_cffi.Session(proxy=PROXY, impersonate="chrome")
    OUT.mkdir(exist_ok=True)
    manifest = {}
    seen_all = set()

    # 继承上一轮的已下载 URL
    old = Path("wpm_manifest.json")
    if old.exists():
        try:
            prev = json.loads(old.read_text(encoding="utf-8"))
            for urls in prev.values():
                seen_all |= set(urls)
            print(f"继承上轮 {len(seen_all)} 个 URL")
        except Exception:
            pass

    for base in SITES:
        host = re.sub(r"^https?://", "", base)
        print(f"\n=== {host}", flush=True)
        urls = set()
        tested = 0
        for term in TERMS:
            r = get(s, f"{base}/wp-json/wp/v2/media?search={term}&per_page=100")
            tested += 1
            if not r or r.status_code != 200:
                time.sleep(0.25)
                continue
            try:
                items = r.json()
            except Exception:
                continue
            before = len(urls)
            for x in items:
                u = x.get("source_url") or ""
                if ARCH.search(u):
                    urls.add(u)
            if len(urls) > before:
                print(f"  {term:16s} +{len(urls)-before}  累计 {len(urls)}", flush=True)
            time.sleep(0.22)

        new = urls - seen_all
        print(f"  ★ {host}: 命中 {len(urls)}，其中新的 {len(new)}", flush=True)
        manifest[host] = sorted(urls)
        seen_all |= urls

        if not new:
            continue

        sub = OUT / host.replace(".", "_")
        sub.mkdir(exist_ok=True)
        got = psd_n = 0
        for url in sorted(new):
            name = re.sub(r"[^\w.\-]+", "_", url.split("/")[-1])[:120]
            dest = sub / name
            if dest.exists() and dest.stat().st_size > 1000:
                got += 1
                continue
            rr = get(s, url, tries=2)
            if not rr or rr.status_code != 200 or len(rr.content) < 500:
                continue
            dest.write_bytes(rr.content)
            got += 1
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
            print(f"    ✓ {len(rr.content)//1024:>6}KB PSD={cnt} {name[:54]}", flush=True)
            time.sleep(0.15)
        print(f"  -> {host}: 下载 {got}/{len(new)}，解出 PSD {psd_n}", flush=True)
        time.sleep(0.8)

    Path("wpm_manifest2.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()