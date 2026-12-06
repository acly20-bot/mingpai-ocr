# 铭牌识别｜v1.21 正式发布候选

- [正式入口](https://acly20-bot.github.io/mingpai-ocr/)：v1.20.2；[测试入口](https://acly20-bot.github.io/mingpai-ocr/test-photoquality/)：v1.21.0-rc.1（待手机联动验收）。
- 阶段3.1–3.4 功能验收通过；新增批量修改后联动顶部默认信息，正式发布候选尚待手机验收。
- [RC1 发布 Actions](https://github.com/acly20-bot/mingpai-ocr/actions/runs/47676651874)，提交 `f1804a8c6bb2997445ad4aa63957da7523c9d0cf`。
- 版本检测：启动后延迟8秒检查一次、设置手动检查和手动安全应用；无运行期轮询、无空闲自动应用。
- 飞书 SCF sync `5.2.3-v121-stage33-test1`、export `1.1.2-v121-stage34-test1` 已部署且通过实机验收。

## 部署与回滚

- [冻结基线](https://github.com/acly20-bot/mingpai-ocr/tree/release-baseline/v1202-verified) `d2cea2f07fa8229b31c440730effa54291aac525`，实际已验收 Pages 产物，14文件 SHA-256 锁定。
- [发布工作流](.github/workflows/deploy-paddleocr.yml) 从固定基线恢复正式及测试入口，保留已验收的中间 shell 补丁，但不再下载阶段3.1、3.3中间 COS 主程序；正式及测试入口缓存独立。
- 正式 COS `assets/index-v1202-update-test2.js`，SHA-256 `cfd7e6c31cd9845273e05ff39a87a19db16ce3e0e4f495eeea7ed311015158a0`。
- RC1 COS `assets/index-v1210-release-rc1.js`，SHA-256 `b0a10be3d26486762dc2b5439b4d04364cb883cfad24a361c33bba23a8d077d2`。
- 上一已验收测试版 v1.21.0-test.2.2：`index-v1210-stage33-test2.1.js`，SHA-256 `22ef0d22fa01f35c674bdde758dac70e87db16ec89002125380c7957080ac61a`，保留以供回滚。
- 保留上一正式版基线 `release-baseline/v1201-verified` 和 `index-v1201-stability-test1.4.js`、v1.20.0 R1 基线 `release-baseline/v1200-r1-verified` 和 `index-v1200-multiphoto-r1.js`。历史基线和提交不改。
- 保留 OCR 模型、WASM、运行库、Worker、`lims-export-v1190-test4.1.js` 与多图回归测试；升级不清理浏览器数据。
- 当前仓库公开，SCF 完整部署包保留在本地与项目会话，不公开飞书标识、密钥或环境变量。

## 导出兼容约定

- 微信下载严格匹配单位名称与检定员，下载令牌同时携带双条件，准备和下载阶段重新校验。
- 默认最近检定日期向前6天（共7个自然日）；保留强检、非强检、统计汇总三表、温湿度及既有统计规则。统计列为单位名称、设备名称、检定日期、数量、备注；同设备跨日期分行，多日期备注总数，相关单元格合并，单位末尾合计。
- 原 v1.0.8 备份说明可从历史提交恢复；已不属于当前构建依赖。

下一步：RC1 联动验收通过后统一发布 v1.21 正式版。
