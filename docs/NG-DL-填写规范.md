# Nigeria DL 填写规范（基于卡面版式反推）

> 卡面：`dl-nigeria` 747×986（2023 版 FRSC 全国统一卡面）
> 索引区原文：`INDEX: BG-Blood group, F/MARKS-Facial marks, REP-No. of replacement, REN-No. of renewals, HT-Height, GL-Glasses, D OF B-Date of birth`

---

## 一、字段全表

| 卡面标签 | layout 键 | 现实含义 | 格式 | 合法取值 |
|---|---|---|---|---|
| `L/NO` | `passportNo` | Licence Number（FRSC 发证号） | `AAA12345BB` | 3 位发证机关代码 + 5 位流水 + 2 位校验字母 |
| 右上角（`CLASS D`） | `extra1` | **驾照分类**（≠ 联网等级） | `Class A`–`H`，大型车 `Class 0`–`9` | `D` = 普通小型车，非自动挡 |
| `D of B` | `dob` | Date of Birth | `DD-MM-YYYY` | 与 NIN 登记一致 |
| `EXP` | `expiryDate` | 到期日 | `DD-MM-YYYY` | 新证 3 年 / 续证 5 年 |
| （压印区）| `fullName` | 持照人姓名 | `SURNAME FIRSTNAME` | 全大写，与 NIN 一致 |
| （压印区）| `address` | 住址 | 多行，22–34 字符/行 | 与 NIN/NINS 单地址一致 |
| `SEX` | `sex` | 性别 | 单字符 | `M` / `F`（不写 Male/Female） |
| `HT` | 无槽位 | Height | 纯数字，厘米 | `175`（不写 cm） |
| `BG` | 无槽位 | Blood Group | 8 种之一 | `A+ A- B+ B- O+ O- AB+ AB-` |
| `GL` | 无槽位 | Glasses | `YES` / `NO` | 空白=未申报 |
| `F/MARKS` | 无槽位 | Facial Marks | 描述文本 | 无则 `NIL` |
| `REN` | 无槽位 | Renewal No. | 纯数字 | 首证 `001` |
| `N of K` | 无槽位 | **Next of Kin**（≠ 国籍） | 姓名 + 电话两行 | 真实联系方式 |
| `DATE OF 1st ISS` | `issueDate` | **首次**发证日（不是本次） | `DD-MM-YYYY` | 续证不变 |
| `HOLDER'S SIGNATURE` | 签名图 | 持照人手签 | PNG 透明底 | — |
| 背面 `cardSerial` | `cardSerial` | 卡序列号 | **16 位纯数字** | FRSC 系统生成，无算法可推 |
| 压印 ghost 小像 | `ghostPhoto` | 二次防伪头像 | 同主照片缩至 89×116 | α≈0.45 |

---

## 二、五个最容易错的地方

1. **`CLASS D` ≠ 联网等级**
   数字 0–9 是大型车/商用车的分级，不是"驾照等级 4 / 5"。小型车写的是字母 `D`。

2. **`N of K` 是紧急联系人，不是国籍**
   卡上根本没有国籍字段（国籍由 L/NO 前缀 + NIN 推导）。

3. **`DATE OF 1st ISS` 是首次发证日**
   续证不改变它。真正的"本次签发日"卡上无槽位。

4. **`GL` 只能 YES / NO**
   写"有"或"是"直接露馅。

5. **日期一律 `DD-MM-YYYY`**
   写 `15 AUG 1990` 会撞上 `EXP` 标签（两者间距仅 240px）。

---

## 三、`sampleData` 与真实卡面的偏差

`layout.json` 的样例数据里：

```json
{ "bp": "LAGOS", "addr": "14 VICTORIA ISLAND RD, LAGOS", "extra1": "CLASS D", "serial": "4829103748291034" }
```

`bp`（birthplace）**没有对应槽位**（`hasBirthplace: false`），因为它只存在于 SampleData 里，不会被渲染。
`addr` 也不会自动映射到 `address` —— 渲染器只读 `layout.fields` 的键名。所以传数据时**必须用长键**：

```powershell
node scripts/render.mjs dl-nigeria kyc out '{"fullName":"ADEBAYO CHUKWUEMEKA","address":"14 VICTORIA ISLAND RD, LAGOS"}'
```

---

## 四、可渲染槽位总览

```
passportNo  [125,135]   L/NO
extra1      [584,131]   CLASS
dob         [346,190]   D of B
expiryDate  [586,188]   EXP
fullName    [270,211]   姓名（压印区）
address     [271,232]   住址（多行，lineHeight 20）
sex         [316,315]   SEX
issueDate   [416,416]   DATE OF 1st ISS
cardSerial  [234,540]   背面序列号
```

**只有 9 个可编辑槽位。** HT / BG / GL / F/MARKS / REN / N of K 全部烘在 base.png 里 —— 这是栅格化的固有限制，要改这 6 个字段只能靠二次绘制。

---

## 五、源码位置

- 渲染器：`scripts/render.mjs`
- 限宽表：`scripts/limit.json`（200 套 × 1672 字段）
- 素材：`kyc/dl-nigeria-{layout.json,base.png,overlay.png}`
- 字体：`fonts/`（Segoe UI 用系统字体，OCR-B / Courier / 宋体 / 星楷已本地化）
