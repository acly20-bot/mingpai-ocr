# 铭牌识别｜v1.20.0

- [正式入口](https://acly20-bot.github.io/mingpai-ocr/)和[测试入口](https://acly20-bot.github.io/mingpai-ocr/test-photoquality/)均为 **v1.20.0**，使用同一个已验收的补拍主程序。
- 发布提交：`80d220c1712a38962daee995991741d04706d833`；[GitHub Actions #404](https://github.com/acly20-bot/mingpai-ocr/actions/runs/47150474669)。
- 拍照和快速审核均可补拍，每条记录一张主图和一张补图。单图识别保留；多图合并时保护手动修改，支持分段长编号及合并 OCR 原文。队列统计统一单行显示为“识别中0/等待0”。
- 补拍专项已通过手机验收；三星 Z Flip4 的识别异常暂未解决。

## 部署资源

- GitHub Pages 发布入口、Service Worker、版本配置和共享识别规则 r15（100 条）。[发布工作流](.github/workflows/deploy-paddleocr.yml)从固定的完整基线 `4a1a352501a22b1eabfae5363297a6a5b08d353c` 构建。
- 腾讯云 COS 主程序：`assets/index-v1200-multiphoto-test53.js`（文件名虽含 test，正式版也用它）；SHA-256：`76ae1086559e7fbc252a5d47f7f2bd28041d65c8e30ce6fff3390427fe97455f`。保留共享 OCR 模型、WASM、运行库和 Worker。
- 普通浏览器导出保留 COS 模块 `assets/lims-export-v1190-test4.1.js`。飞书 SCF 未随本次发版更新：sync `v5.2.0-v119-test61`，export `v1.1.1-v1191-test42`。
- 主图、补图与未确认记录按原流程保存在当前浏览器；版本升级无需清除浏览器数据。

## 回滚和维护

- 上一稳定正式版 v1.19.1：配置提交 `bc89161f07318f732abfd7bd77dc8896feb51f2a`，保留 COS `assets/index-B81hyAdU-v1191-date-test4.2.4-unified.js`。
- 保留 v1.19.0 和 v1.18.7 的已有回滚资源、SCF 备份和固定构建基线。
- `tools/multiphoto/merge.test.mjs` 和 `merge.mjs` 供当前发布工作流做回归检查。旧 test.2 打包源码保存在 `test/v1.20.0-test.2-cos`，不再留在 main。
