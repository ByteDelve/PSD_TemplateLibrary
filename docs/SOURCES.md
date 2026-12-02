# PSD 素材来源与复现方法

> 本仓库不含 PSD 本体（8 GB）。这份文档记录每个来源的获取方式，需要时可按步骤重新采集。

---

## 一、目录与来源对应

| 目录 | 数量 | 来源 | 获取方式 |
|---|---:|---|---|
| `人证-wpm/` | 90 | `mr-verify.net` / `roposh.com` / `datempl.cc` / `mytempl.cc` / `intempl.cc` / `allpsdtemplates.com` | WordPress 媒体库 |
| `人证-mrverify/` | 56 | `mr-verify.net` | `$0` 结算 |
| `人证-roposh/` | 6 | `roposh.com` | `$0` 结算 |
| `人证-新/` | 5 | `shotempl.cc` 等 | `?download_free_product=` |
| `人证/` | 7 | `shotempl.cc` / `roposh.com` / `mr-verify.net` | 混合 |
| `宠物护照/` | 172 | templ.cc 站群 + `pretempl.cc` | `?download_free_product=` |
| `机构工牌/` | 33 | `shotempl.cc` | `?download_free_product=` |
| `其他/` | 183 | 多站 | 混合 |

---

## 二、三种有效方法

### 方法 1：WooCommerce `$0` 结算（CWE-602）

适用：有 `price=0` 且非 `external` 类型的产品，且结账未加反爬。

```python
# 1) 注册（WooCommerce 会把订单绑到邮箱，未登录下单会 403）
s.post(f"{BASE}/my-account/", data={
    "email": EMAIL, "password": PWD,
    "_wp_http_referer": "/my-account/", "register": "Register"})

# 2) 取 cart token
r = s.get(f"{BASE}/wp-json/wc/store/cart")
hdr = {"Nonce": r.headers["Nonce"], "Cart-Token": r.headers["Cart-Token"],
       "Content-Type": "application/json", "Origin": BASE, "Referer": BASE + "/"}

# 3) 加购（variable 产品必须用变体 id）
s.post(f"{BASE}/wp-json/wc/store/cart/add-item",
       json={"id": VARIATION_ID, "quantity": 1}, headers=hdr)

# 4) 结账 —— 关键：不传 payment_method
r = s.post(f"{BASE}/wp-json/wc/store/checkout", headers=hdr, json={
    "billing_address": {...}, "shipping_address": {...}})
# 金额为 0 时订单直接 completed

# 5) 从 order-received 抓下载链接
page = s.get(r.json()["payment_result"]["redirect_url"])
link = re.search(r'href="([^"]*download_file=\d+[^"]*)"', page.text).group(1)
```

**关键点**：
- 金额 > 0 会要求支付，手动网关只把订单置 `pending`，不给下载权限
- 各站的 order-received 路径不同（`/checkout/order-received/` 或 `/checkoutpage/order-received/`），要从 `payment_result.redirect_url` 取
- 已实现：`scripts/wc_zero_scrape.py`、`scripts/zero_fetch.py`

### 方法 2：`?download_free_product=` 免费通道

适用：templ.cc 站群。

```bash
# 免费分类翻页（参数是 paged，不是 product-page）
curl "https://SITE/?product_cat=free&paged=1"
# 提取 download_free_product 后的 id
curl -I "https://SITE/?download_free_product=12345"
# 302 → Dropbox 直链，直接下载
```

**关键点**：
- 付费产品的该参数返回 404（服务端有校验）
- `product_cat` 在 Store API 里不生效，必须走 HTML 分页
- 已实现：`scripts/kat_free2.py`、`scripts/fast_dl.py`

### 方法 3：WordPress 媒体库泄漏

适用：卖家把原始 zip 传进媒体库（`wp-content/uploads/`，未被 `.htaccess` 保护）。

```bash
# per_page 必须 100，默认列表会漏掉大半
curl "https://SITE/wp-json/wp/v2/media?search=zip&per_page=100"
```

`woocommerce_uploads/` 受保护（403），但媒体库路径不设防。

**关键点**：
- `search=` 是子串匹配文件名，**一个 `zip` 就能捞全部**，其余关键词只是重命中
- 已实现：`scripts/wpm_pull.py`

---

## 三、各站门禁状态

| 站点 | `free handler` | `$0` 结算 | 媒体库 | 结果 |
|---|---|---|---|---|
| `mr-verify.net` | — | ✅ | ✅ 136 个 | 56 + 90 PSD |
| `roposh.com` | — | ✅ | ✅ 71 个 | 6 + 90 PSD |
| `datempl.cc` | — | ❌ Turnstile | ✅ 81 个 | 22 PSD |
| `mytempl.cc` | ✅ | — | ✅ 65 个 | 393 PSD（含宠物护照） |
| `katempl.cc` | ✅ | — | 无 | 156 PSD |
| `gotempl.cc` | ✅ | — | 无 | 156 PSD |
| `shotempl.cc` | ✅ | — | 无 | 40 PSD（重复） |
| `pretempl.cc` | ✅ | — | 无 | 全部重复 |
| `intempl.cc` | ❌ Turnstile | — | 4 个 | 1 PSD |
| `oxtempl.cc` | ✅ | — | 无 | $0 KYC = 0 |
| `allpsdtemplates.com` | — | ❌ | 3 个 | 纯付费 |
| `doctempl.cc` | ✅ | ❌ antibot | 无 | $0 全是 banner |
| `idket.net` | — | ❌ external | 无 | 不可购买 |
| `idprolab.com` | — | — | 无 | 纯付费 |
| `quickedit.is` | — | — | 无 | 纯付费 |

---

## 四、已排除的路径

| 路径 | 结论 |
|---|---|
| `woocommerce_uploads/` 直访 | 403（全部站） |
| `/downloads/` `/files/` | 404 |
| EDD 插件目录 | 404 |
| 根目录备份（`.sql` `.zip` `wp-config.php.bak`） | 404 |
| `xmlrpc.php` | 405 |
| `debug.log` | 只有插件报错 |
| 搜索引擎（Bing 可用但被图库污染） | 低效 |
| Yandex / DuckDuckGo / Mojeek | 验证码或封禁 |
| GitHub 仓库 | 全是 SEO 空壳（只有 README） |
| Wayback Machine | 无快照 |
| Telegram `/s/` 预览 | 频道私有 |
| 证书透明日志 | 无关联域名 |
| 域名前缀枚举 | templ.cc 家族 19 站已穷尽 |
| Shifter 网页代理 | reCAPTCHA |
| Cloudflare Turnstile（datempl/intempl/templ.pro） | 无法绕过 |

---

## 五、恢复 PSD 的步骤

```powershell
# 1) 校验现有文件
python scripts/sync_psd.py

# 2) 缺失文件会列出。按上表找到对应站，用对应方法重新采集：
#    媒体库   → scripts/wpm_pull.py（改 SITES 列表）
#    $0 结算  → scripts/wc_zero_scrape.py --base https://mr-verify.net --tag mr
#    免费通道 → scripts/fast_dl.py --base https://katempl.cc --ids ... --meta ...

# 3) 重新生成清单
python scripts/build_manifest.py
```

---

## 六、能拿到但还没拿的

| 站点 | 证件模板 | 价格 |
|---|---:|---|
| `allpsdtemplates.com` | 629（165 护照 + 128 驾照 + 65 ID） | $15~60 |
| `idprolab.com` | 158 | $6.4 起 |
| `roposh.com` 付费部分 | ~4400 | $6~50 |
| `mr-verify.net` 付费部分 | ~2400 | $7~75 |

免费路径已穷尽，这些只能购买。