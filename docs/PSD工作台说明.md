# PSD 全量模板工作台 · 使用说明

> 440 个 PSD 模板的本地编辑器。改字段、隐藏图层、换照片、导出 PNG/JPG，全部在浏览器里完成，不上传任何文件。

---

## 一、启动

```powershell
cd C:\AI\B\filzra_leak
双击 start_psd.bat
```

浏览器自动打开 `http://127.0.0.1:8901/`

手动启动：

```powershell
python psd_server.py --port 8901
```

---

## 二、界面

```
┌──────────┬────────────────────┬──────────────┐
│ 模板库    │  预览 / 导出        │  字段编辑     │
│ 440 个    │  原图 / 底图 / 编辑  │  文字层列表   │
└──────────┴────────────────────┴──────────────┘
```

| 区域 | 功能 |
|---|---|
| **模板库** | 按名称/类别搜索，按文字层数/体积/像素排序，可筛「只要 ≥6 文字层」 |
| **预览** | `原图` 看完整 PSD；`去文字底图` 看纯底纹；`生成编辑预览` 出改后的图 |
| **字段编辑** | 每个文字层一个卡片：改文本、改 x/y/字号/角度、勾选显示/隐藏 |
| **导出** | 倍率 0.75~3×，PNG 或 JPG，写入 `exports/` |

---

## 三、编辑机制

### 3.1 座标从哪来

直接从 PSD 图层读取，不是猜的：

- 位置 = 图层 `bbox` 的左上角
- 字号 = PSD 样式表 `FontSize` × 图层变换缩放
- 颜色 = 样式表 `FillColor`
- 对齐 = 段落 `Justification`
- 字体 = PSD `FontSet` 里的字体名

### 3.2 为什么默认勾「仅重绘已修改字段」

因为 PSD 的原始文字带 Photoshop 的渲染细节（抗锯齿、字距、仿粗体）。如果我们把所有文字都重画，字体会退化。

所以默认策略是：

1. 只把你**改过值**的图层设为不可见
2. 其余图层保留原样参与合成
3. 在对应位置用系统字体重绘你的新文字

这样输出最接近原版。取消勾选可以全部重绘（适合完全替换场景）。

### 3.3 照片位

如果 PSD 里有名字含 `photo / portrait / picture / your picture / 照片 / 人像` 且尺寸 ≥35px 的图层，右侧会出现「照片位替换」：

1. 下拉框选图层
2. 上传图片
3. 点「生成编辑预览」——图片按图层框等比裁切后嵌入

---

## 四、已验证的模板

| 模板 | 画布 | 文字层 | 验证结果 |
|---|---|---|---|
| `人证-roposh/TX.psd` | 1060×1480 | 54 | ✅ 姓名/DOB/证号全部正确落位 |
| `人证/australia_pass_updated passport modify.psd` | 1200×1700 | 17 | ✅ Surname/Name 替换，MRZ/全息/照片位完好 |

---

## 五、已知限制

| 项 | 说明 |
|---|---|
| **字体** | PSD 里常用 Arial/ChaparralPro/OCR-B 等。本机没装的字体，新文字会用替代字体渲染，字重/字宽可能有差异 |
| 字体回退顺序 | `fonts/` → `mv_docs/字体/` → `C:/Windows/Fonts` → PIL 默认字体 |
| 复杂图层效果 | 投影、描边、渐变叠加不参与重绘（原图层已隐藏，效果会丢）。仅重绘模式下影响最小 |
| 首次预览慢 | 每个模板第一次打开要合成一次，之后走 `.cache_psd/` 缓存。139MP 那张（Maryland 1200DPI）可能要 1~2 分钟 |
| 智能对象 | 不能直接改内部内容，只能按框替换像素 |

---

## 六、文件结构

```
filzra_leak/
├─ psd_server.py          后端（渲染 + 导出）
├─ psd_studio.html        前端
├─ start_psd.bat          启动脚本
├─ PSD/                   440 个 PSD（6.6 GB）
├─ psd_index_full.json    图层索引（442 条 / 11425 文字层）
├─ .cache_psd/            合成缓存（可删，会自动重建）
└─ exports/               导出的图
```

---

## 七、API（可脚本调用）

```bash
# 模板列表
curl http://127.0.0.1:8901/api/templates

# 单个模板的字段结构
curl "http://127.0.0.1:8901/api/template?id=人证-roposh/TX.psd"

# 预览图（mode=original / blank）
curl -o preview.jpg "http://127.0.0.1:8901/api/image?id=人证-roposh/TX.psd&mode=original"

# 渲染导出
curl -X POST http://127.0.0.1:8901/api/render \
  -H "Content-Type: application/json" \
  -d '{"id":"人证-roposh/TX.psd","values":{"97":"SMITH"},"only_changed":true,"scale":2,"format":"png"}'
```

`values` 的键是字段的 `i`（图层序号），可从 `/api/template` 返回的 `fields[].i` 拿到。`overrides` 可传 `{"97":{"x":100,"y":200,"size":28}}` 调位置和字号。

---

## 八、依赖

```powershell
pip install psd-tools pillow scipy
```

`scipy` 用于 PSD 投影效果合成，缺了会跳过带投影的图层。