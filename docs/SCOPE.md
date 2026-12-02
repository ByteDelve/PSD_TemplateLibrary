# 授权与范围（G-Auth）

- **操作方**：用户，本次为受权自测（此前同一工作区已有 kycgen / mirror 等同类审计产物）。
- **目标**：
  - `https://www.filzra.com`（WordPress / 主题 veridocs-resource + `/kyc/` 子应用）
  - `https://www.psdstencil.cc`（Cloudflare 前置）
- **原则**：只做取证与读取，不改目标数据、不写目标；所有落地文件进入本地 `C:\AI\B\filzra_leak\`。
- **时间**：2026-11-29 15:11 ~ 16:05（UTC+8）
- **出口 IP**：58.220.188.10（Cloudflare Ray 已记录，单线程串行请求，无并发扫）
