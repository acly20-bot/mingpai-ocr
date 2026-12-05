# 铭牌识别｜v1.20.2

- [正式入口](https://acly20-bot.github.io/mingpai-ocr/)：v1.20.2；[测试入口](https://acly20-bot.github.io/mingpai-ocr/test-photoquality/)：v1.20.2-test.2 (R3)。两者共用同一个手机验收通过的 COS 主程序。
- [正式发布 Actions](https://github.com/acly20-bot/mingpai-ocr/actions/runs/47501328776)，提交 `ebb5c6366162beba842684b394ca2a1c77847e48`；阶段 2.2 及正式版迁移实测均通过。
- 版本检测：启动后延迟 8 秒检查一次、设置手动检查和手动安全应用；无运行期轮询、无空闲自动应用。
- 支持主图/补图、叠图缩略图、快速审核、手动字段保护，修复制造号码相邻行与厂名候选；三星 Z Flip4 异常暂不测试。

## 部署与回滚

- [冻结基线](https://github.com/acly20-bot/mingpai-ocr/tree/release-baseline/v1202-verified) `d2cea2f07fa8229b31c440730effa54291aac525`，取自实际已验收 Pages 产物，14 文件 SHA-256 锁定。
- [发布工作流](.github/workflows/deploy-paddleocr.yml) 只恢复固定基线、验证当前 COS 主程序及测试，不再执行历史补丁链。正式及测试入口缓存独立。
- COS `assets/index-v1202-update-test2.js`，SHA-256 `cfd7e6c31cd9845273e05ff39a87a19db16ce3e0e4f495eeea7ed311015158a0`；保留 OCR 模型、WASM、运行库、Worker、`lims-export-v1190-test4.1.js`。
- 上一正式版回滚保留 `release-baseline/v1201-verified` 及 `index-v1201-stability-test1.4.js`；v1.20.0 R1 回滚保留 `release-baseline/v1200-r1-verified` 及 `index-v1200-multiphoto-r1.js`。历史基线和提交不改。
- 飞书 SCF sync `v5.2.0-v119-test61`、export `v1.1.1-v1191-test42` 不变；保留 SCF 备份与多图回归测试。升级不清理浏览器数据。
- 下一阶段：3 飞书同步与云端优化。
