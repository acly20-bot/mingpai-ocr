# 铭牌识别｜当前发布状态（2026-12-01）

- 正式稳定版 **v1.19.0**：https://acly20-bot.github.io/mingpai-ocr/
- 唯一测试版 **v1.19.0-test.6.1**：https://acly20-bot.github.io/mingpai-ocr/test-photoquality/
- 用户已完成 test.6.1 全部验收及正式路径最终回归，均正常。
- 正式发布提交：`2cfd4e8fd30c7fb9485d502dd72da10fdaff1c72`；[Actions 成功记录](https://github.com/acly20-bot/mingpai-ocr/actions/runs/46475543545)。
- 稳定发布配置快照：[`release-baseline/v1190-verified`](https://github.com/acly20-bot/mingpai-ocr/tree/release-baseline/v1190-verified)。该分支保存已验收发布工作流，不是独立完整 Pages 文件树；构建仍依赖固定的 v1.18.6 完整基线。

## 当前部署资源
- COS 正式及测试共用：`index-B81hyAdU-v1190-cloud-test6.1.js`；不得因文件名包含 test 而删除。
- 普通浏览器延迟加载导出模块：`lims-export-v1190-test4.1.js`，保持不压缩。
- SCF sync：v5.2.0-v119-test61；export：v1.1.0-v119-test61。兼容旧版接口。
- 微信新版 Excel 在服务端执行 DEFLATE 压缩，不在网页启动、识别及审核过程中增加压缩计算。
- 共享识别规则 r14，94 条；识别规则修复独立发布，不改变应用版本号。

## 已验收功能
设备属性知识库、检定组/强检/证书模板、组别筛选、顶部与设备卡片优化、快速审核与翻页、重拍照与重识别、飞书新增字段同步、新版三工作表 Excel、LIMS 导入、微信云端压缩导出。保留原本地记录、离线识别、批量队列、温湿度及历史记录兼容。

## 发布和回滚
- 当前工作流：[`deploy-paddleocr.yml`](.github/workflows/deploy-paddleocr.yml)，从固定完整基线 `4a1a352501a22b1eabfae5363297a6a5b08d353c` 构建并应用已验收补丁。
- v1.18.7 回滚发布配置提交：`3c73e995166f6c6f48ba435009217346bf7de2ee`（正式 v1.18.7 + 测试 test.6.1）。保留 `index-B81hyAdU-v1187-photoquality-test4-queuefix.js`。
- test.5.3 回滚主程序暂保留，及旧 SCF 源码备份；公共 OCR 资源不删除。
- 后续功能或性能变更先在唯一测试路径验收，再合入正式；不得清除用户 IndexedDB 数据。
- Edge 偶发静态预览接受手动刷新；旧版兼容事项不因本次发布自动视为修复。
