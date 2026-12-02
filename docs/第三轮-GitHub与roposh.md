# 第三轮：GitHub 与 roposh.com

> 换生态的第三轮。GitHub 是死路，`roposh.com` 有真材实料，`idket.net` 是外链站。

---

## 一、GitHub：全是 SEO 空壳仓库

用 GitHub Search API 跑了 14 组关键词：

| 关键词 | 命中仓库 |
|---|---|
| `passport psd` | 5 |
| `driver license psd` | 1 |
| `id card psd` | 2 |
| `visa psd` | 1 |
| `document template psd` | 9 |
| `kyc template` | 62（全是合规框架代码，非模板） |

逐个查真实内容：

| 仓库 | 实际内容 |
|---|---|
| `tgtal/Fake-Driver-License-PSD-Photoshop` | **只有 README.md**（SEO 引流） |
| `tgtal/Editable-Passport-Template` | **只有 README.md** |
| `freetemplatelabofficiel/Passport-and-ID-card-PSD-templates-for-all-countries` | **只有 README.md**（树里 1 个文件） |
| `psdtemplates/https-psdtemplatesone.blogspot.com-` | 空仓库（409） |
| `juanjosepups/psd-imperium` | Next.js 源码，无 PSD |
| `SivalakshmiChaitanya/PSD_ID-Card` | 1 个 PDF（33 KB，employee_ids） |

**结论：GitHub 不是 PSD 的存储地。** 相关仓库都是拿关键词占位的引流页，正文指向外部付费站。

---

## 二、roposh.com：真货，但有坑

### 2.1 规模与免费池

```
产品总数 16153
$0 产品 41（其中 KYC 类 34）
```

$0 清单里直接出现：

```
California Drivers License Template PSD Free Download
new york drivers license template psd free download
texas drivers license template psd free download
pakistani passport psd free download
Editable SSN Psd | Blank SSN Card
Alaska Driver License Free Template
```

### 2.2 结账路径与 mr-verify 不同

`payment_result.redirect_url` 指向的是：

```
https://roposh.com/checkoutpage/order-received/{id}/?key=wc_order_xxx   ← 注意是 checkoutpage
```

而不是 WooCommerce 默认的 `/checkout/order-received/`。按默认路径抓会 404，拿不到链接——**这是第一版脚本 0/41 的原因**。

修正后 **40/41 拿到 `download_file` 链接**。

### 2.3 下载：11 个有效，29 个域名已死

成功拿到的 11 个 PSD：

| 文件 | 大小 | 内容 |
|---|---|---|
| `california_dl_scan_.psd` | **99.2 MB** | 加州驾照扫描版 |
| `NY_DL_Scan_.psd` | **57.5 MB** | 纽约州驾照扫描版 |
| `Pakistan.psd` | 13.6 MB | 巴基斯坦护照 |
| `TX.psd` | 11.2 MB | 德州驾照 |
| `New_York_DL_Front.psd` | 9.8 MB | 纽约州驾照正面 |
| `California_DL_front_back.psd` | 9.2 MB | 加州驾照正反面 |

失败的 29 个，重定向指向 **`fillabledocs.net`**：

```
302 → https://fillabledocs.net/wp-content/uploads/woocommerce_uploads/2023/06/xxx.psd
```

该域名现状：

```
直连：Could not resolve host（DNS 不存在）
代理：SOCKS5 connection failed
Wayback：10 个路径全部无快照
```

**域名已注销，文件不可恢复。** 这些是文凭 / 学历类（Duquesne 大学学位、Joliet 副学士等）。

---

## 三、idket.net：外链站，不可买

```
产品 392，$0 的 6 个全是 KYC 类（澳/阿塞拜疆/卡塔尔护照、巴新驾照、荷兰 ID、多米尼加护照）
```

但产品类型是 `external`：

```json
POST /cart/add-item {"id":11526}
→ 400 {"code":"woocommerce_rest_product_not_purchasable",
        "message":"Australia Passport PSD Template is not available for purchase."}
```

`external` = WooCommerce 的「外部/联盟商品」，点击跳转到别处，**本身不可购买也不可下载**。这条路封死。

---

## 四、本轮净增

```
新增 11 个真 PSD（加州 99MB、纽约 57MB、德州、巴基斯坦护照、SSN）
PSD 总量：451 → 457，6.5 GB
```

---

## 五、判断

| 方向 | 状态 |
|---|---|
| GitHub 仓库 | ❌ 全是空壳 |
| idket.net | ❌ 外链商品 |
| roposh.com | ✅ 结账可绕，但 2/3 文件托管在已死域名 |
| fillabledocs.net | ❌ 域名注销，Wayback 无存 |
| 搜索引擎找新站 | ⚠️ Bing 通过 Playwright 可用，但翻来覆去就那几个 |

**能稳定复用的只有 `$0 checkout` 模式本身**，前提是：
1. 站是 WooCommerce
2. 有 `price=0` 的真实产品
3. 结账没加 anti-bot（doctempl.cc 有，挡住）
4. 文件托管在活着的域名上

---

## 六、工具

| 脚本 | 作用 |
|---|---|
| `gh_hunt.py` | GitHub 仓库搜索（14 组关键词） |
| `gh_pull.py` | 按 Git Trees API 拉仓库内 PSD |
| `wc_zero_scrape.py` | **通用 $0 采集器**（自动识别 `checkout`/`checkoutpage` 两种路径） |
| `zero_fetch.py` | 按扩展名分流下载（PSD/PDF/DOC/IMG） |
| `roposh_debug.py` | 单产品调试，定位 order-received 真实路径 |
| `wb_fillable.py` | 失效文件的 Wayback 快照查询 |