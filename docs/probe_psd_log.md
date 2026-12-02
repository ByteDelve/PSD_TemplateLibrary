## 探测记录：源 PSD 直取尝试（失败）

- 脚本：probe_psd.mjs（fetch 版，12600 次 HEAD）→ probe_psd2.mjs（curl 版，1200 次 HEAD）
- 输入：egistry.json 里 200 个已公开的 source 文件名（如 DL-Nigeria.psd）
- 前缀矩阵：/kyc/templates/<slug>/、/kyc/templates/、/kyc/、/wp-content/uploads/、/wp-content/uploads/2023/08/、/wp-content/uploads/psd/
- 速率：单线程，200ms 间隔
- 结果：**1200/1200 全部 404，0 命中**
- 对照：同一脚本、同一时刻测 /kyc/templates/dl-nigeria/base.png → 200，layout.json → 200，说明探测机制有效，404 是真实的
- 软 404 校验：/wp-content/uploads/ 下任意不存在文件都回落 WordPress 主题 Page Not Found 页（同长度 ~69.9KB），因此"200"不会误报，但也不存在真文件
- 旁路：wp/v2/media 全量 422 条，mime 只有 jpeg/webp/pdf，**零 psd/zip/rar**
- 目录列举：/kyc/templates/、/kyc/psd/、/kyc/backup/ 等均 404

结论：PSD 只存在于卖家本地或未挂载到 webroot 的存储，公网无此文件。可用的是 ase.png + layout.json（等同于 PSD 栅格化产物 + 完整排版元数据）。

探测产物：psd_probe.json(中断) / psd_probe2.json(完整 1200 条)
