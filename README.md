# 铭牌识别｜v1.23.7 + r17

- [正式入口](https://acly20-bot.github.io/mingpai-ocr/)；[独立测试入口](https://acly20-bot.github.io/mingpai-ocr/test-photoquality/)（v1.23.7-test.1，保留回执诊断及安全补传入口）。
- 2027-01-01 本人授权正式与测试同步修复温湿度格式：整数去掉全零小数部分，非整数及空值保留；仅8个网页壳变化，旧数据、识别及同步协议不改。微信云端导出需单独更新现有导出云函数至 E3h envint。
- 2026-12-31 本人验收 E3h 导出修复，批准正式发布。[Actions 正式发布](https://github.com/acly20-bot/mingpai-ocr/actions/runs/52937947632)；[v1.23.6 冻结源](https://github.com/acly20-bot/mingpai-ocr/tree/release-baseline/v1236-excel-e3h-verified) `8faf053f538b7c66c6e56abbfff903b9c7a2a439`。
- 稳定版复用已验收 U1 主程序与 r17 规则；模型、WASM、Worker、知识库、扫码与本地数据不变。SCF export E3h、sync D3 不变。两条实际待核对记录已安全补传。
- E3h 本地与微信云导出统一强检/非强检25列；类别、温湿度、日期与隐藏列、统计格式保留。导出文件名：首条单位名称＋实际检定日期跨度。完成日期为当天＋7天，按 `yyyy-mm-dd` 文本缓存。
- 当前构建从冻结源恢复 v1.23.5（含旧正式回退）后离线重建测试壳与正式壳，全632产物 SHA-256 锁定。只校验当前 E3h 导出 COS，历史 E1/E2 模块不再是线上构建依赖。当前和上一正式所需的运行资源保留，删除历史云资源前确认旧客户端均升级并备份。
- 历史未使用的构建脚本仅从 main 移除，冻结源分支仍完整保留。无需清缓存或重新迁移数据库。公开仓库内不提交云密钥或业务数据。

## 历史说明（v1.21.0）

# 铭牌识别｜v1.21.0

- [正式入口](https://acly20-bot.github.io/mingpai-ocr/)：v1.21.0；[测试入口](https://acly20-bot.github.io/mingpai-ocr/test-photoquality/)：v1.21.0（正式同版）。
- 阶段3.1–3.4 功能验收通过；新增批量修改后联动顶部默认信息，RC.1 六项手机验收通过，正式及测试统一使用同一份主程序。
- [正式发布 Actions](https://github.com/acly20-bot/mingpai-ocr/actions/runs/47677910692)，提交 `de61b1833d732adf8b2bc296cc4485700a0ea69c`，build/deploy 均通过；正式迁移4项实测通过。
- [RC1 发布 Actions](https://github.com/acly20-bot/mingpai-ocr/actions/runs/47676651874)，提交 `f1804a8c6bb2997445ad4aa63957da7523c9d0cf`。
- 版本检测：启动后延迟8秒检查一次、设置手动检查和手动安全应用；无运行期轮询、无空闲自动应用。
- 飞书 SCF sync `5.2.3-v121-stage33-test1`、export `1.1.2-v121-stage34-test1` 已部署且通过实机验收。

## 部署与回滚

- [冻结基线](https://github.com/acly20-bot/mingpai-ocr/tree/release-baseline/v1210-verified) `c90f91d761893481c60aa80169affb0c435f852f`，来自正式发布实际 Pages 产物15999667425，14文件 SHA-256 锁定；上一正式基线 `release-baseline/v1202-verified` 保留。
- [发布工作流](.github/workflows/deploy-paddleocr.yml) 直接恢复新固定基线，只下载当前主程序用于校验，不再执行历史补丁或下载旧测试主程序。正式及测试入口缓存独立，发布文件逐字节校验。
- 上一正式版回滚 COS `assets/index-v1202-update-test2.js`，SHA-256 `cfd7e6c31cd9845273e05ff39a87a19db16ce3e0e4f495eeea7ed311015158a0`。
- 正式及测试 COS `assets/index-v1210-release-rc1.js`，SHA-256 `b0a10be3d26486762dc2b5439b4d04364cb883cfad24a361c33bba23a8d077d2`。
- 上一已验收测试版 v1.21.0-test.2.2：`index-v1210-stage33-test2.1.js`，SHA-256 `22ef0d22fa01f35c674bdde758dac70e87db16ec89002125380c7957080ac61a`，新构建不依赖此文件；全部旧测试设备升级后，可先本地备份再从 COS 删除。
- 保留上一正式版基线 `release-baseline/v1201-verified` 和 `index-v1201-stability-test1.4.js`、v1.20.0 R1 基线 `release-baseline/v1200-r1-verified` 和 `index-v1200-multiphoto-r1.js`。历史基线和提交不改。
- 保留 OCR 模型、WASM、运行库、Worker、`lims-export-v1190-test4.1.js` 与多图回归测试；升级不清理浏览器数据。
- 当前仓库公开，SCF 完整部署包保留在本地与项目会话，不公开飞书标识、密钥或环境变量。

## 导出兼容约定

- 微信下载严格匹配单位名称与检定员，下载令牌同时携带双条件，准备和下载阶段重新校验。
- 默认最近检定日期向前6天（共7个自然日）；保留强检、非强检、统计汇总三表、温湿度及既有统计规则。统计列为单位名称、设备名称、检定日期、数量、备注；同设备跨日期分行，多日期备注总数，相关单元格合并，单位末尾合计。
- 原 v1.0.8 备份说明可从历史提交恢复；已不属于当前构建依赖。

下一步：阶段4，本地数据读取与保护；先审计 IndexedDB 查询、图片及队列恢复机制，再决定改动。
