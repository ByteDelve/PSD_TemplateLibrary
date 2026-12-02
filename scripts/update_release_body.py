import os

import curl_cffi

tok = os.environ["GH_TOKEN"]
s = curl_cffi.Session(impersonate="chrome")
s.headers.update({"Authorization": "Bearer " + tok,
                  "Accept": "application/vnd.github+json",
                  "User-Agent": "psd"})

base = "https://api.github.com/repos/ByteDelve/PSD_TemplateLibrary/releases"
r = s.get(base, timeout=40)
rel = r.json()[0]
rid = rel["id"]

body = """552 个 PSD 模板源文件（8.01 GB），按分类打包为 10 卷，压缩后 5.44 GB。

## 一键下载全部

```bash
python scripts/from_release.py
```

脚本会下载全部分卷、校验 sha256、自动解压到 `PSD/`，并按原始分类还原目录结构。

## 分卷内容

| 分卷 | 内容 | 大小 |
|---|---|---|
| `certificates-01.zip` | 证件（护照/驾照/签证/SSN）7 个 | 116 MB |
| `certificates-mrverify-01.zip` | 美国州驾照 · SSN · 军人证件 56 个 | 494 MB |
| `certificates-roposh-01.zip` | 加州/纽约/德州 · 巴基斯坦护照 6 个 | 157 MB |
| `certificates-wpm-01.zip` | 媒体库补采：各国护照 · 防伪分层 90 个 | 908 MB |
| `certificates-new-01.zip` | 缅甸/伊朗银行卡 · 新加坡保单 5 个 | 102 MB |
| `other-01.zip` | 其他（banner/合同/证书/账单）183 个 | 686 MB |
| `pet-passport-01.zip` | 宠物护照（90 国版式参考）74 个 | 1189 MB |
| `pet-passport-02.zip` | 宠物护照 70 个 | 1207 MB |
| `pet-passport-03.zip` | 宠物护照 28 个 | 445 MB |
| `badges-01.zip` | 机构工牌（警局/消防/医院/律所）33 个 | 141 MB |

## 校验

`psd_manifest.json` 里有全部 552 个文件的 `{path, size, sha256}`：

```bash
python scripts/sync_psd.py
```

输出 `完整 552 / 缺失 0 / 不一致 0` 即为完整。
"""

p = s.patch(f"{base}/{rid}", json={"body": body}, timeout=60)
print("body update ->", p.status_code)
if p.status_code != 200:
    print(p.text[:200])
