# Copilot 汉化插件（本地插件包）

把 GitHub Copilot 桌面版（macOS）的汉化做成一个挂在**官方原版**上的本地插件：
不再维护副本 App，/Applications 里始终只有一个官方 Copilot。

## 组成

| 文件 | 作用 |
|---|---|
| `plugin_apply.sh` | 应用引擎：比对主程序哈希 → 备份新版 → 打补丁 → rename 替换写回 → ad-hoc 重签名 → 记录状态 |
| `CopilotZhHelper.app` | 辅助程序：watcher 以它的身份运行，持有系统「应用程序管理」授权（**勿重编，重编会使授权失效**） |
| `~/Library/LaunchAgents/com.anliways.copilotzh.plist` | watcher：监控主程序文件变化（官方更新）+ 每 30 分钟兜底检查 |
| `state/pristine.bin` / `pristine.sha` | 官方原版主程序备份与哈希 |
| `state/applied.sha` | 当前已汉化主程序的哈希 |
| `state/applied_dict.sha` | 汉化时所用词典的哈希；词典更新后 watcher 会据此自动重打 |
| `plugin.log` | 运行日志（「汉化应用完成」= 成功） |
| `../patch_full.py` + `../dict_merged.json` | 补丁器（资源表自动定位，适配新版本）与词典（精确 4,509 + 正则 183，只含界面文案） |

## 日常

- 正常打开 Copilot 即中文，什么都不用管。
- 官方更新覆盖汉化后，watcher 会在几分钟内自动重新应用，并弹通知「Copilot 汉化已应用」。
- 若应用正开着时来了更新，watcher 会等应用退出后再处理（或等下一轮检查）。

## 卸载（还原官方原版）

```sh
zsh ~/copilot-zh-mac/plugin/uninstall_plugin.sh
```

移除 watcher 并把主程序还原为备份的官方原版（GitHub 签名校验恢复通过）。

## 已知问题（重要）

- 词条 **"Home" 永远不要翻译**：它在应用里是内部标识符（键盘键名 / 目录键），
  不是界面文案。译成「主页」后应用会在启动、尤其是登录刷新阶段触发视图崩溃
  （"Something went wrong" 错误页，Reload 无效）——2026-11-28 二分实测定位，
  `plugin_apply.sh` 已通过 `PATCH_DENY="Home"` 永久排除（损失仅 26 处替换中的
  "Home" 字面量，保守版词典下全量 5,827 处）。以后加排除词条只往这个名单里加。
- 保守策略（2026-11-28 起）：词典只收录出现在界面资源中的文案（4,509 条），
  且 `plugin_apply.sh` 里的 `PATCH_SKIP` 永久排除 51 个数据/库类 bundle
  （gemoji 表情数据、vendor-*、诊断页、语法高亮与主题数据等），这些资源整体不译。
- 若再遇视图崩溃：先还原 pristine 看原版是否正常（隔离是补丁还是应用问题），
  再用 `patch_full.py` 的 `PATCH_SKIP`（按 bundle 名子串）/ `PATCH_DENY`（按词条）
  二分定位；分析工具 `analyze_hits.py` 可列出每个 bundle 命中的词条。

## 已知边界

- 汉化本质仍是改官方二进制 + ad-hoc 重签名；应用内「检查更新」如常使用即可，
  更新后由 watcher 接管重打（不要在意签名身份变化，功能不受影响）。
- 服务端下发的内容（卡片介绍等）与代码拼接串不在覆盖范围，与补丁版相同。
- launchd 后台会节流补丁进程，一次重打约 1–6 分钟属正常。
