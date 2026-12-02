#!/usr/bin/env python3
"""
urnetwork_proxy.py —— 通过 URnetwork (bringyour.com) 免费 guest 网络获取出口代理

原理：
  1. POST /auth/network-create      → 建 guest 网络，拿 by_jwt
  2. GET  /network/provider-locations → 可选国家/地区清单
  3. POST /network/auth-client       → 建代理凭据，返回 socks5 / https / wg 配置

用法：
  python urnetwork_proxy.py                        # 随机 location，打印可用代理
  python urnetwork_proxy.py --cc us                # 指定国家
  python urnetwork_proxy.py --cc us --strong       # 只要 strong_privacy 节点
  python urnetwork_proxy.py --cc us --save proxies.json
  python urnetwork_proxy.py --cc us --test         # 建好后立刻测出口 IP

依赖：pip install curl_cffi
"""

import argparse
import json
import random
import string
import sys
import uuid
from zoneinfo import available_timezones

try:
    import curl_cffi
except ImportError:
    sys.exit("缺少依赖：pip install curl_cffi")

API = "https://api.bringyour.com"
FORCE_ENABLE_WG = True

LOCALE_PAIRS = [
    ["en-US", "en"], ["en-GB", "en"], ["es-ES", "es"], ["fr-FR", "fr"],
    ["de-DE", "de"], ["ja-JP", "ja"], ["pt-BR", "pt"], ["ko-KR", "ko"],
]


def pick_random_tz() -> str:
    try:
        zones = [tz for tz in available_timezones() if "/" in tz and "etc" not in tz.lower()]
    except Exception:
        zones = []
    if not zones:
        # Windows 上 zoneinfo 常缺 tzdata，用固定候选兜底
        zones = [
            "America/New_York", "America/Chicago", "America/Los_Angeles",
            "Europe/London", "Europe/Berlin", "Europe/Paris", "Europe/Madrid",
            "Asia/Tokyo", "Asia/Seoul", "Asia/Singapore", "Asia/Shanghai",
            "America/Sao_Paulo", "Australia/Sydney",
        ]
    return random.choice(zones)


def generate_signup_body():
    """返回 (body, time_zone, locales)"""
    tz = pick_random_tz()
    locales = random.choice(LOCALE_PAIRS)
    body = {
        "time_zone": tz,
        "locales": locales,
        "guest_mode": True,
        "network_name": f"guest-{uuid.uuid4()}",
        "terms": True,
        "product_updates": False,
    }
    return body, tz, locales


def generate_create_auth_body(tz: str, locales: list, location: dict) -> dict:
    return {
        "description": f"HTTPS proxy · {location['name']}",
        "device_spec": "ur.io proxy https",
        "proxy_config": {
            "enable_wg": FORCE_ENABLE_WG,
            "initial_device_state": {
                "location": {
                    "connect_location_id": {
                        "location_id": location["country_location_id"],
                    }
                }
            },
        },
        "time_zone": tz,
        "locale": locales[0],
        "locales": locales,
    }


def filter_locations(locations: list, cc: str, strong_privacy: bool) -> list:
    out = []
    for loc in locations:
        if cc and loc.get("country_code", "").lower() != cc.lower():
            continue
        if strong_privacy and not loc.get("strong_privacy"):
            continue
        out.append(loc)
    return out


def create_proxy(cc: str = "", strong_privacy: bool = False,
                 up_proxy: str = "", verbose: bool = True) -> dict:
    """建一个 guest 网络并签发一份代理凭据，返回 {https_url, socks_url, wg_conf, location}"""
    s = curl_cffi.Session(impersonate="chrome", proxy=up_proxy or None)

    signup_body, tz, locales = generate_signup_body()
    if verbose:
        print("[1] network-create:", signup_body["network_name"], signup_body["time_zone"])

    r = s.post(f"{API}/auth/network-create", json=signup_body, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"network-create {r.status_code}: {r.text[:300]}")
    jwt = r.json()["network"]["by_jwt"]
    s.headers["authorization"] = f"Bearer {jwt}"
    if verbose:
        print("    jwt:", jwt[:24] + "...")

    r = s.get(f"{API}/network/provider-locations", timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"provider-locations {r.status_code}: {r.text[:300]}")
    locations = r.json()["locations"]
    if verbose:
        print(f"[2] locations: {len(locations)} 条")

    choices = filter_locations(locations, cc, strong_privacy)
    if not choices:
        codes = sorted({l.get("country_code", "?").lower() for l in locations})
        raise RuntimeError(
            f"没有匹配的 location（cc={cc!r} strong={strong_privacy}）。可用国家：{', '.join(codes)}"
        )
    location = random.choice(choices)
    if verbose:
        print("    选中:", location.get("name"), "/", location.get("country_code"),
              "strong=", location.get("strong_privacy"))

    body = generate_create_auth_body(tz, locales, location)
    r = s.post(f"{API}/network/auth-client", json=body, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"auth-client {r.status_code}: {r.text[:400]}")

    result = r.json()["proxy_config_result"]
    auth_token = result["auth_token"]
    proxy_host = result["proxy_host"]
    socks_port = result["socks_proxy_port"]

    wg_conf = ""
    if FORCE_ENABLE_WG:
        try:
            wg_conf = result["wg_config"]["config"]
        except Exception:
            wg_conf = ""

    return {
        "https_url": result.get("https_proxy_url", ""),
        "socks_url": f"socks5h://{auth_token}:x@{proxy_host}:{socks_port}",
        "wg_conf": wg_conf,
        "location": {
            "name": location.get("name"),
            "country_code": location.get("country_code"),
            "strong_privacy": location.get("strong_privacy"),
        },
    }


def test_proxy(proxy_url: str, verbose: bool = True) -> str:
    """用给定代理打一次出口 IP"""
    s = curl_cffi.Session(impersonate="chrome", proxy=proxy_url)
    try:
        r = s.get("https://api.ipify.org", timeout=25)
        ip = r.text.strip()
        if verbose:
            print("    出口 IP:", ip)
        return ip
    except Exception as e:
        if verbose:
            print("    出口 IP 测试失败:", type(e).__name__, str(e)[:120])
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cc", default="", help="国家代码，如 us / de / jp")
    ap.add_argument("--strong", action="store_true", help="只要 strong_privacy 节点")
    ap.add_argument("--count", type=int, default=1, help="签发几份凭据")
    ap.add_argument("--test", action="store_true", help="建好后测出口 IP")
    ap.add_argument("--save", default="", help="结果写入 json 文件")
    ap.add_argument("--up-proxy", default="", help="上级代理（若本机也要走代理）")
    args = ap.parse_args()

    results = []
    for i in range(args.count):
        print(f"\n===== 凭据 {i + 1}/{args.count} =====")
        try:
            p = create_proxy(cc=args.cc, strong_privacy=args.strong, up_proxy=args.up_proxy)
        except RuntimeError as e:
            print("失败:", e)
            if i == 0:
                sys.exit(1)
            continue
        print("    socks5:", p["socks_url"])
        print("    https :", p["https_url"][:90] + ("..." if len(p["https_url"]) > 90 else ""))
        print("    wg    :", "有" if p["wg_conf"] else "无")
        if args.test:
            test_proxy(p["socks_url"])
        results.append(p)

    if args.save and results:
        with open(args.save, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n已写入 {args.save}（{len(results)} 条）")


if __name__ == "__main__":
    main()