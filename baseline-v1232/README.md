# 铭牌识别 v1.23.2 已验收冻结基线

正式 v1.23.2 与测试 v1.23.1-test.7，以 [Actions #473](https://github.com/acly20-bot/mingpai-ocr/actions/runs/50321805258) 实际发布产物为准。实机验收通过。源发布提交为 `328582c9d5bd0d0f5c274bb16d447ca166352627`。

本分支继承已冻结的 v1.23.0 归档 17 分卷，再只应用 8 个正式/测试壳文件差异，复原正式/测试/刷题完整 626 文件。无需下载旧 test.1 COS 程序复原静态文件；浏览器仍用清单里的原有 COS 运行库。不会重写 v1.23.0 历史。

从本分支的固定 Git 提交检出后，在空目录恢复（只输出静态文件，不发布）：

    python3 -I baseline-v1232/restore.py --output app
    python3 -I baseline-v1232/restore.py --output rollback-app --rollback-formal-v1231

后一条恢复 v1.23.1 正式根四件，测试 v1.23.1-test.7、两份 r16、整个刷题和其它文件不变。此为本机备份/回退复验，不是线上回退授权。回退入口仍需其两件 COS 主程序；不要删 v1.23.0 和此处三个入口的 COS 资源，也不要删共享 ORT、WASM、Worker、模型或独立 LIMS 导出工具。

SHA 与源记载在 manifest.json。Pages 整树 SHA-256 使用路径到单文件 SHA-256 的 JSON，UTF-8、路径按键排序、紧凑序列化。把源分卷、原清单、增量和最终整树一并核验才算恢复成功。工作流仅使用固定 Git SHA；今后发新版本时建立新的验证层，不覆写本分支。
