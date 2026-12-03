import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

RID = 466961003
base = "https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/releases"

body = """完整素材包：552 个 PSD + 511 份文档 + Filzra 200 套底图。

## 一键还原全部

```bash
python scripts/from_release.py --all
```

脚本会下载全部分卷、校验 sha256、自动解压到对应目录。

## 分卷清单

### PSD 素材（10 卷 · 5.32 GB）

| 分卷 | 内容 | 大小 |
|---|---|---|
| `certificates-01.zip` | 证件（护照/驾照/签证/SSN）7 个 | 116 MB |
| `certificates-mrverify-01.zip` | 美国州驾照 · SSN · 军人证件 56 个 | 494 MB |
| `certificates-roposh-01.zip` | 加州/纽约/德州 · 巴基斯坦护照 6 个 | 157 MB |
| `certificates-wpm-01.zip` | 各国护照 · 防伪分层 90 个 | 908 MB |
| `certificates-new-01.zip` | 缅甸/伊朗银行卡 · 新加坡保单 5 个 | 102 MB |
| `other-01.zip` | banner / 合同 / 证书 / 账单 183 个 | 686 MB |
| `pet-passport-01.zip` | 宠物护照（90 国版式参考）74 个 | 1189 MB |
| `pet-passport-02.zip` | 宠物护照 70 个 | 1207 MB |
| `pet-passport-03.zip` | 宠物护照 28 个 | 445 MB |
| `badges-01.zip` | 机构工牌 33 个 | 141 MB |

### 文档与底图（3 卷 · 498 MB）

| 分卷 | 内容 | 大小 |
|---|---|---|
| `mv-docs-01.zip` | 511 份预订确认单 + 证件 + 账单 + 字体 581 个 | 247 MB |
| `kyc-assets-01.zip` | Filzra 200 套底图/layout/overlay 601 个 | 242 MB |
| `fonts-01.zip` | 站点字体 OCR-B / 仿宋 / 行楷 / Courier | 9 MB |

## 校验

| 文件 | 说明 |
|---|---|
| `psd_manifest.json` | 552 个 PSD 的 `{path, size, sha256}` |
| `psd_release_manifest.json` | 13 个分卷的 `{name, size, sha256, url}` |

```bash
python scripts/sync_psd.py      # 校验 PSD 完整性
python scripts/verify_release_links.py   # 校验下载链接可用性
```
"""

r = s.patch(f"{base}/{RID}", json={"body": body}, timeout=60)
print("body update ->", r.status_code)
if r.status_code != 200:
    print(r.text[:200])
