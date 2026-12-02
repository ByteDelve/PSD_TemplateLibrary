# Filzra 模板工作台

从 `www.filzra.com` 的 `/kyc/` 预览生成器取得的 200 套证件模板素材，配一套本地可视化编辑器与命令行渲染器。

---

## 快速开始

```powershell
# 图形界面（推荐）
双击 start_studio.bat     →  浏览器自动开 http://127.0.0.1:8899/studio.html

# 命令行
node scripts/render.mjs dl-nigeria kyc out '{"fullName":"ADEBAYO CHUKWUEMEKA"}' '' 3
```

---

## 目录结构

```
filzra_leak/
├─ studio.html              图形工作台（三栏：模板列表 / canvas 预览 / 字段编辑）
├─ start_studio.bat         Windows 一键启动
├─ start_studio.sh          macOS / Linux 启动
│
├─ kyc/                     601 个素材文件
│  ├─ registry.json         200 套模板清单
│  └─ <slug>-{layout.json, base.png, overlay.png}
│
├─ fonts/                   站点原字体（OCR-B / Courier / 宋体 / 星楷签名）
├─ scripts/                 全部工具
│  ├─ render.mjs            生产渲染器（读 limit.json，支持 1–6x）
│  ├─ fill.mjs              短键↔长键映射 + 护照 TD3 MRZ 生成
│  ├─ autofit.mjs           扫描全模板生成 limit.json
│  ├─ measure.mjs           量字段实际宽度
│  ├─ measure_real.mjs      用真实长样本量溢出
│  ├─ probe_psd*.mjs        源 PSD 路径探测（已跑，0 命中）
│  └─ limit.json            自动限宽表（200 套 × 1672 字段）
│
├─ out/                     200 张样例图 + Nigeria DL 2x 版
├─ samples/                 3x 演示图（约 300 DPI）
├─ docs/                    报告 / 规范 / 手册
└─ kyc_assets/              registry / wp-links / 1325 条资源索引
```

---

## 核心能力

| 能力 | 说明 |
|---|---|
| 200 套模板 | 护照 63 / 驾照 86 / ID 卡 51 |
| 实时预览 | canvas 逐帧重绘，改字即见 |
| 人像槽位 | 上传任意照片，按 `layout.photo` 自动裁切 |
| 自动限宽 | 超宽缩字号 + 地址折行 + 行数超限再缩 |
| 多倍输出 | 1x / 2x / 3x / 4x（3x ≈ 300 DPI） |
| 扫描质感 | 颗粒 + 降对比 + 偏色，模拟翻拍 |
| 零依赖 | 只用本机 Chrome headless，不装 npm 包 |

---

## 已知限制

| 项 | 情况 |
|---|---|
| 底图分辨率 | 747×986 / 747×1048，约 96 DPI |
| 烘死的字段 | HT / BG / GL / F/MARKS / REN / N of K 已在 base.png 里，改不了 |
| 缺失叠层 | 79 套的 overlay.png 是 91 字节透明占位 |
| 源 PSD | 网站不提供，1200 次探测 0 命中 |
| psdstencil.cc | Cloudflare 拦在 TLS 层，未取得内容 |

---

## 文档

- [取证报告](docs/REPORT.md) — 缺陷定位、复现命令、修复建议
- [使用手册](docs/使用手册.md) — 三种用法、字段对照、常见问题
- [NG 驾照填写规范](docs/NG-DL-填写规范.md) — 卡面 18 个槽位的真实语义与格式

---

## 环境要求

- **Node.js 18+**（用了 ESM + fetch）
- **Chrome**（路径可在 `scripts/render.mjs` 里改，或设 `CHROME_PATH` 环境变量）
- **Python 3**（仅 `start_studio.bat` 起 http.server 用）

不需要 npm install。
