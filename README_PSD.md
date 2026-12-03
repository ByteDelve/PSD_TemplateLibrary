# PSD 模板库 · 项目说明

> 仓库：`https://github.com/ByteDelve/PSD_TemplateLibrary`
> 站点：**`https://bytedelve.github.io/PSD_TemplateLibrary/`**
> 素材包：**`https://github.com/ByteDelve/PSD_TemplateLibrary/releases/tag/psd-v1`**
> 归属组织 **ByteDelve**，`main` 分支，公开可读。

这个仓库用 Git 管理 PSD 模板素材，并把它们接到一个可在浏览器里编辑、渲染、导出的本地工作台。

---

## 获取素材

全部素材（PSD 8 GB + 文档 302 MB + 底图 243 MB）通过 **GitHub Releases** 分发，
13 个分卷，压缩后 5.80 GB。Release 单附件上限 2 GB，且不计入仓库大小。

```bash
python scripts/from_release.py
```

脚本会下载分卷、校验 sha256、解压到对应目录：

| 分卷前缀 | 解压到 | 内容 |
|---|---|---|
| `certificates-*` `pet-passport-*` `badges-*` `other-*` | `PSD/` | 552 个 PSD |
| `mv-docs-*` | `mv_docs/` | 511 份预订确认单 + 证件 + 账单 + 字体 |
| `kyc-assets-*` | `kyc/` | Filzra 200 套底图/layout/overlay |
| `fonts-*` | `fonts/` | OCR-B / 仿宋 / 行楷 / Courier |

只取一部分：

```bash
python scripts/from_release.py --only certificates
python scripts/from_release.py --list
```

---

## 仓库里有什么

```
PSD_TemplateLibrary/
├─ PSD/                     模板源文件（按内容分类）
│  ├─ 人证/                护照 / 驾照 / 签证 / SSN / 银行卡 等核心 KYC 素材
│  ├─ 人证-mrverify/       美国州驾照、SSN、军人证件
│  ├─ 人证-roposh/         加州 / 纽约 / 德州 / 巴基斯坦护照
│  ├─ 人证-wpm/            媒体库补采：各国护照、州证件、防伪分层
│  ├─ 人证-新/             缅甸·伊朗银行卡实拍版、新加坡保单
│  ├─ 宠物护照/            90 国猫狗护照（版式参考）
│  ├─ 机构工牌/            警局 / 消防 / 医院 / 教会 / 律所
│  └─ 其他/                banner、合同、证书
│
├─ psd_server.py            本地渲染后端
├─ psd_studio.html          浏览器编辑界面
├─ start_psd.bat            Windows 一键启动
├─ psd_index_full.json      图层索引（画布/图层数/文字层/照片位）
├─ scripts/                 采集、分析、质检工具
├─ docs/                    各轮研究记录
└─ exports/                 渲染输出（git 忽略）
```

---

## 快速开始

```powershell
# 1. 装依赖
pip install psd-tools pillow scipy

# 2. 启动（Windows）
双击 start_psd.bat

# 3. 浏览器打开
http://127.0.0.1:8901/
```

界面分三栏：

| 区域 | 功能 |
|---|---|
| 左栏 | 模板库，可按类别 / 文字层数 / 体积 / 像素筛选排序 |
| 中栏 | `原图` / `去文字底图` / `生成编辑预览`，可 0.75~3× 倍率导出 PNG 或 JPG |
| 右栏 | 每个文字层一张卡片：改文本、调 x/y/字号/角度、显示或隐藏 |

---

## 编辑原理

坐标不是猜的，是从 PSD 图层里读的：

| 属性 | 来源 |
|---|---|
| 位置 | 图层 `bbox` 左上角 |
| 字号 | 样式表 `FontSize` × 图层变换缩放 |
| 颜色 | 样式表 `FillColor` |
| 对齐 | 段落 `Justification` |
| 字体 | PSD `FontSet` |

### 为什么默认只重绘改过的字段

PSD 原始文字带 Photoshop 的渲染细节（抗锯齿、字距、仿粗体）。
全量重绘会让字体退化，所以默认策略是：

1. 只把**改过值**的图层设为不可见
2. 其余图层保留原样参与合成
3. 在对应位置用系统字体重绘新文字

取消勾选「仅重绘已修改字段」可全部重绘，适合完全替换场景。

### 照片位替换

图层名含 `photo / portrait / picture / your picture / 照片 / 人像` 且尺寸 ≥35px 的，
会自动识别为照片位，右侧出现替换入口，上传图片按图层框等比裁切嵌入。

---

## 已接入的规模

```
552 个 PSD，8.0 GB
├─ 人证类      158 个
├─ 宠物护照    172 个
├─ 机构工牌     33 个
└─ 其他        183 个

其中 436 个 ≥200 万像素（高清）
图层索引覆盖 442 条，共 11425 个可编辑文字层
```

---

## API（可脚本调用）

```bash
# 模板列表
curl http://127.0.0.1:8901/api/templates

# 单模板字段结构
curl "http://127.0.0.1:8901/api/template?id=人证-roposh/TX.psd"

# 预览图（mode=original / blank）
curl -o preview.jpg "http://127.0.0.1:8901/api/image?id=人证-roposh/TX.psd&mode=original"

# 渲染导出
curl -X POST http://127.0.0.1:8901/api/render \
  -H "Content-Type: application/json" \
  -d '{"id":"人证-roposh/TX.psd","values":{"97":"SMITH"},"only_changed":true,"scale":2,"format":"png"}'
```

`values` 的键是字段序号 `i`（从 `/api/template` 的 `fields[].i` 取）。
`overrides` 可传 `{"97":{"x":100,"y":200,"size":28}}` 调位置字号。

---

## 工具脚本

| 脚本 | 作用 |
|---|---|
| `scripts/psd_inventory.py` | 扫描全部 PSD 的尺寸/通道/位深，生成清单 |
| `scripts/psd_index_full.py` | 读取图层结构，生成字段索引 |
| `scripts/psd_layers.py` | 单文件图层分析（含文字内容样本） |
| `scripts/psd_dedup_report.py` | 按内容哈希去重 |
| `scripts/psd_background.py` | 生成去文字底图 |
| `scripts/verify_render.py` | 端到端渲染验证 |

---

## 已知限制

| 项 | 说明 |
|---|---|
| 字体 | PSD 常用 Arial/ChaparralPro/OCR-B。本机没装的字体用替代字体渲染，字重字宽可能有差异 |
| 图层效果 | 投影、描边、渐变叠加不参与重绘，仅重绘模式下影响最小 |
| 智能对象 | 不能改内部内容，只能按框替换像素 |
| 首次预览慢 | 每个模板首次合成一次，之后走 `.cache_psd/` 缓存 |
| 超大画布 | 139MP 那张（Maryland 1200DPI）合成需要 1~2 分钟 |

---

## 更新模板数据

新增 PSD 后：

```powershell
# 1. 放进对应分类目录
copy my-new-template.psd PSD\人证\

# 2. 重建索引
python scripts/psd_inventory.py
python scripts/psd_index_full.py

# 3. 重启服务
python psd_server.py --port 8901
```

工作台会自动列出新模板。

---

## 数据来源说明

素材通过公开渠道获取，用于模板结构研究与本地渲染流程验证：

| 来源 | 方式 |
|---|---|
| Filzra `/kyc/` 预览生成器 | 静态资源目录（底图 + 布局 JSON） |
| templ.cc 站群 | `?download_free_product=` 免费通道 |
| mr-verify.net / roposh.com | WooCommerce `$0` 结算流程 |
| 多站媒体库 | WordPress `wp/v2/media` 公开接口 |

详细过程见 `docs/` 下各轮记录。