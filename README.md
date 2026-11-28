**简体中文** · English（本文中英对照）

# GitHub Copilot 汉化插件 · macOS

GitHub Copilot 桌面版没有官方中文。这个插件把汉化直接打在你 Mac 上的官方应用上——只保留一个原版 App，官方更新后自动重新汉化。

*GitHub Copilot Desktop ships without a Chinese UI. This plugin applies a Chinese localization directly to the official app on your Mac — one single official app, automatically re-localized after every official update.*

![平台](https://img.shields.io/badge/macOS-Apple%20Silicon-4B6EF5?style=flat-square&logo=apple&logoColor=white) ![实测版本](https://img.shields.io/badge/Copilot%20Desktop-v1.5.0-4B6EF5?style=flat-square&logo=github&logoColor=white) ![词典](https://img.shields.io/badge/词典-9%2C780%20条-2EA44F?style=flat-square) ![许可证](https://img.shields.io/badge/许可证-MIT-2EA44F?style=flat-square)

### 原地汉化，不多一个 App

直接修改 `/Applications/GitHub Copilot.app` 本体，不装副本、不维护分叉版本。

*In-place patching of `/Applications/GitHub Copilot.app` itself — no duplicate app, no fork to maintain.*

### 官方更新后，自动重新汉化

后台 watcher 监控主程序变化：官方更新覆盖汉化后，几分钟内自动重新应用，并弹出通知。

*A background watcher detects official updates and re-applies the localization within minutes, with a notification.*

### 只译界面

界面词典 4,509 条精确翻译 + 183 条正则规则，实测替换 5,827 处。词条只收录实际出现在界面资源中的文案；表情数据、第三方库、诊断页等非界面资源整体不碰，稳定性优先。

*A UI-only dictionary of 4,509 exact entries + 183 regex rules; 5,827 replacements applied in testing. Data and library bundles are left untouched for stability.*

### 随时可还原

安装前完整备份官方原版主程序，一条命令卸载并恢复 GitHub 官方签名。

*The pristine official binary is backed up before patching; one command uninstalls and restores the official signature.*

### 安全黑名单

个别字面量是程序内部标识符而非文案（例如 `Home`），已加入永不翻译名单（现 50 条），避免应用崩溃。

*A safety denylist (50 entries): a few literals are internal identifiers, not UI text (e.g. `Home`); they are never translated, which prevents app crashes.*

## 可以做什么

- 把 GitHub Copilot 桌面版（macOS）的界面文案替换为简体中文，词典从应用自身的界面文案中逐条整理、逐条审定。
- 官方每次更新后自动恢复汉化，不需要手动重打。
- 随时一条命令完整还原官方原版。

## 环境要求

- MacBook / Mac，**Apple Silicon**（实测机型：MacBook Pro，M4 芯片）。Intel Mac 未实测（主程序布局不同，不保证可用）
- macOS（需支持 LaunchAgent 与「应用程序管理」授权的版本）
- GitHub Copilot 桌面版（实测 v1.5.0；补丁器会自动定位资源表，可适配后续版本偏移变化）
- Python 3 + `brotli`（补丁器依赖）

## 安装

> ⚠️ 脚本默认插件位于 `~/copilot-zh-mac`，请克隆到这个路径，不要改名。
> *The scripts assume the plugin lives at `~/copilot-zh-mac`. Clone to exactly that path.*

```sh
git clone https://github.com/Anliways/github-copilot-zh-mac.git ~/copilot-zh-mac
cd ~/copilot-zh-mac
zsh plugin/install_plugin.sh
```

安装脚本会依次：校验原版签名 → 备份原版主程序 → 构建辅助程序 `CopilotZhHelper.app` → 安装 watcher → 首次应用汉化。

**唯一需要你动手的一步（只做一次）**：脚本会打开系统设置，请到
**系统设置 → 隐私与安全性 → 应用程序管理 → 打开 `CopilotZhHelper` 的开关**，
然后回到终端按回车。macOS 的这项权限按应用授予，watcher 必须借辅助程序的身份才能改 `/Applications` 里的应用。

> 注意：不要重新编译 `CopilotZhHelper.app`，重编会改变它的签名指纹（cdhash），已给的授权会失效，需要重新授权。

## 日常使用

- 正常打开 Copilot 就是中文，什么都不用管
- 官方更新后等几分钟，收到「Copilot 汉化已应用」通知即已自动恢复汉化
- 若更新时应用正开着，watcher 会等应用退出后再处理（或等下一轮 30 分钟检查）
- 运行日志：`~/copilot-zh-mac/plugin/plugin.log`

## 工作原理

1. Copilot 桌面版是 Tauri 2 应用，前端 JS 以 brotli 压缩内嵌在主程序的资源表里；补丁器定位资源表（资源表存的是虚拟地址，须经 Mach-O 段映射换算为文件偏移），适配新版本。
2. 解压每个文本资源 → 按词典替换字符串字面量（引号定界，避免误伤代码）→ 降质重压缩塞回原长度、零填充 → 更新资源表长度；个别塞不下的资源用「丢条塞回」：按译文增长量从大到小丢弃少数词条，保住其余替换。
3. 写回必须用「同目录新建文件 + `mv` 覆盖」的 rename 方式：直接覆写已签名应用的主程序会被 macOS 拒绝（`Operation not permitted`）。写回后做 ad-hoc 重签名。
4. watcher（LaunchAgent）监控主程序文件变化：哈希等于已汉化版本就不动；等于备份的原版就直接打补丁；是新哈希（官方更新）就先更新原版备份再打补丁。

更细的说明见 [`plugin/README.md`](plugin/README.md)。

## 风险提示与免责声明

非官方项目，与 GitHub 无关，也不代表 GitHub。使用前请了解：

- **会修改应用本体**：本插件会修改 Copilot 应用二进制并重新签名（ad-hoc），可能影响应用的自动更新行为与官方支持范围。
- **汉化不是 100%**：少数文案由应用运行时从其本地服务下发（例如账号页、会话设置的部分区块），不在本地程序文件里，本地补丁改不到，会保持英文；带实时日期/数量的动态句子同样无法整句替换。
- **标识符风险**：个别英文单词是程序内部标识符，翻译会导致视图崩溃；这类词条已列入永不翻译名单（`PATCH_DENY`，现 50 条）。
- **无担保**：本软件按「现状」提供，使用风险自担。官方更新后若汉化失效或应用异常，先运行卸载脚本还原原版再排查。

## 常见问题

**为什么 `Home`、`System` 等词还是英文？**

它们是程序内部标识符（键名/模式取值），不是界面文案。`Home` 译成「主页」曾导致应用在登录刷新时整窗崩溃，这类词条已永久排除。

**为什么账号页、个别设置区块还是英文？**

这些文案不在本地程序文件里，是应用运行时动态下发的，本地补丁无法触及。本地资源内的界面文案已覆盖（99 个界面资源参与替换）；数据与库类资源（表情数据、第三方库、诊断页等 51 个 bundle）按保守策略整体不译，另有 3 个零余量的微型 bundle 共 16 条因物理长度限制保留英文。

**官方更新后汉化没了怎么办？**

什么都不用做：watcher 会在几分钟内自动重新应用。若长时间未恢复，看 `~/copilot-zh-mac/plugin/plugin.log`，或先卸载还原再重新安装。

**怎么卸载？**

```sh
zsh ~/copilot-zh-mac/plugin/uninstall_plugin.sh
```

移除 watcher 并把主程序还原为备份的官方原版，GitHub 签名校验恢复通过。

## 目录

| 路径 | 内容 |
| --- | --- |
| `patch_full.py` | 补丁器（资源表定位、替换、重压缩回写、丢条塞回） |
| `dict_merged.json` | 界面词典：精确 4,509 条 + 正则 183 条 |
| `analyze_hits.py` | 排查工具：列出每个 bundle 命中的词条 |
| `mine_untranslated.py` | 盘点工具：提取未被词典覆盖的英文文案候选 |
| `plugin/plugin_apply.sh` | 应用引擎：哈希比对 → 备份 → 补丁 → 写回 → 重签名 |
| `plugin/install_plugin.sh` | 一次性安装 |
| `plugin/uninstall_plugin.sh` | 卸载并还原原版 |
| `plugin/helper.applescript` | 辅助程序源码（持有「应用程序管理」授权） |
| `plugin/README.md` | 插件实现细节与排障记录 |

## 参与贡献

问题反馈和改进建议请提交到 [Issues](https://github.com/Anliways/github-copilot-zh-mac/issues)。补充词条时请注意：只收界面文案整句/标签；小写单词多为状态值/枚举，短的大写单词可能是内部标识符——这类词条宁可不译，误译会导致应用崩溃（参见 `PATCH_DENY` 名单）。

## 许可证与致谢

本项目采用 [MIT](LICENSE) 许可证发布。

GitHub、GitHub Copilot 名称与标识归 GitHub, Inc. 所有；本项目为社区非官方汉化，与 GitHub 无关。Copilot 应用本体不在本仓库内，本仓库只包含补丁工具与汉化词典。
