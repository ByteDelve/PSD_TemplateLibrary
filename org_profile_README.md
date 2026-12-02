<div align="center">

# ByteDelve

**文档模板工程 · PSD 图层解析 · 浏览器端渲染**

</div>

---

## 我们在做什么

把 PSD 模板从「设计文件」变成「可编程的渲染资产」：

- 解析 PSD 的图层结构，提取每个文字层的**真实坐标、字号、字体、颜色、对齐**
- 在浏览器里改字段、隐藏图层、替换照片位，直接导出 PNG / JPG
- 不依赖 Photoshop，不需要设计师介入

---

## 主要项目

### [PSD_TemplateLibrary](https://github.com/ByteDelve/PSD_TemplateLibrary)

PSD 模板库与编辑工作台。

| 内容 | 规模 |
|---|---|
| 模板源文件 | 552 个 / 8.0 GB |
| 图层索引 | 442 条，11,425 个可编辑文字层 |
| 高清素材（≥200 万像素） | 436 个 |
| 商品目录 | 55,341 条（14 个供应商） |

**三种编辑能力：**

```
改文字      → 读 PSD 样式表的 FontSize / FillColor / FontSet
隐藏图层    → 只重绘改动过的层，其余保留 Photoshop 原始渲染
换照片位    → 按图层框等比裁切嵌入
```

**快速开始：**

```powershell
git clone https://github.com/ByteDelve/PSD_TemplateLibrary.git
cd PSD_TemplateLibrary
pip install psd-tools pillow scipy
python psd_server.py --port 8901
# 打开 http://127.0.0.1:8901/
```

> PSD 本体（8 GB）不入库，用 `psd_manifest.json`（含 sha256）+ `scripts/sync_psd.py` 校验完整性，
> 按 `docs/SOURCES.md` 的步骤可重新采集。

---

## 技术栈

| 层 | 用到的 |
|---|---|
| PSD 解析 | `psd-tools`、`Pillow`、`scipy`（投影效果合成） |
| 后端 | Python 标准库 `http.server`，零框架依赖 |
| 前端 | 原生 JS + Canvas，无构建步骤 |
| 数据 | 图层索引 JSON、sha256 清单、商品目录 |

---

## 设计取舍

**为什么不直接把 PSD 丢进 Git**

单个 PSD 最大 210 MB，总量 8 GB。GitHub 单文件限 100 MB、仓库建议 <1 GB，
LFS 免费额度也只有 1 GB。所以采用「清单入库 + 本体本地」：

```
仓库里：psd_manifest.json  →  552 条 {path, size, sha256}
本地：  PSD/                →  8 GB 源文件
校验：  scripts/sync_psd.py →  报告缺失/损坏
```

**为什么默认只重绘改动过的字段**

PSD 原始文字带 Photoshop 的渲染细节（抗锯齿、字距、仿粗体）。
全量重绘会让字体退化，所以只把改过的图层设为不可见，其余保留原样参与合成。

---

<div align="center">

**文档模板的自动化，从读懂每一个图层开始**

</div>
