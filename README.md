# GitHub Copilot 汉化插件 · macOS（MacBook）

**GitHub Copilot 桌面版没有官方中文。这个插件把汉化直接打在你 MacBook 上的官方应用上——只保留一个原版 App，官方更新后自动重新汉化。**

*GitHub Copilot Desktop ships without a Chinese UI. This plugin applies a Chinese localization directly to the official app on your MacBook — one single official app, automatically re-localized after every official update.*

---

## 功能特点 / Features

- **原地汉化**：直接修改 `/Applications/GitHub Copilot.app` 本体，不装副本、不多一个 App
  *In-place patching of `/Applications/GitHub Copilot.app` itself — no duplicate app*
- **覆盖量大**：合并词典 7,388 条精确翻译 + 183 条正则规则，实测替换 4,740 处界面文案
  *Large coverage: a merged dictionary of 7,388 exact entries + 183 regex rules; 4,740 replacements applied in testing*
- **自动跟随更新**：官方更新覆盖汉化后，后台 watcher 在几分钟内自动重新应用，并弹出通知
  *Auto re-apply: a background watcher detects official updates and re-applies the localization within minutes, with a notification*
- **随时可还原**：安装前完整备份官方原版主程序，一条命令卸载并恢复 GitHub 官方签名
  *Fully reversible: the pristine official binary is backed up before patching; one command uninstalls and restores the official signature*
- **安全黑名单**：个别字面量是程序内部标识符而非文案（例如 `Home`），已加入永不翻译名单，避免应用崩溃
  *Safety denylist: a few literals are internal identifiers, not UI text (e.g. `Home`); they are never translated, which prevents app crashes*

## 环境要求 / Requirements

- MacBook / Mac，**Apple Silicon**（实测机型：MacBook Pro，M4 芯片）
  *MacBook / Mac with Apple Silicon (tested: MacBook Pro with M4)*
- macOS（需支持 LaunchAgent 与「应用程序管理」授权的版本）
  *macOS with LaunchAgent and "App Management" permission support*
- GitHub Copilot 桌面版（实测 v1.5.0；补丁器会自动定位资源表，可适配后续版本偏移变化）
  *GitHub Copilot Desktop (tested on v1.5.0; the patcher auto-locates the resource table, so it can adapt to offset changes in later versions)*
- Python 3 + `brotli`（补丁器依赖）
  *Python 3 + `brotli` (required by the patcher)*
- Intel Mac 未实测（主程序布局不同，不保证可用）
  *Intel Macs are untested (different binary layout; may not work)*

## 安装 / Installation

> ⚠️ 脚本默认插件位于 `~/copilot-zh-mac`，请克隆/解压到这个路径，不要改名。
> *The scripts assume the plugin lives at `~/copilot-zh-mac`. Clone/extract to exactly that path.*

```sh
git clone <本仓库地址> ~/copilot-zh-mac
cd ~/copilot-zh-mac
zsh plugin/install_plugin.sh
```

安装脚本会依次：校验原版签名 → 备份原版主程序 → 构建辅助程序 `CopilotZhHelper.app` → 安装 watcher → 首次应用汉化。

*The installer verifies the official signature, backs up the pristine binary, builds the `CopilotZhHelper.app` helper, installs the watcher, and applies the localization for the first time.*

**唯一需要你动手的一步（只做一次）**：脚本会打开系统设置，请到
**系统设置 → 隐私与安全性 → 应用程序管理 → 打开 `CopilotZhHelper` 的开关**，
然后回到终端按回车。macOS 的这项权限按应用授予，watcher 必须借辅助程序的身份才能改 `/Applications` 里的应用。

*One manual step (one time only): in **System Settings → Privacy & Security → App Management**, enable the toggle for `CopilotZhHelper`, then press Enter in the terminal. macOS grants this permission per app, and the watcher needs the helper's identity to modify apps inside `/Applications`.*

> 注意：不要重新编译 `CopilotZhHelper.app`，重编会改变它的签名指纹（cdhash），已给的授权会失效，需要重新授权。
> *Note: do not rebuild `CopilotZhHelper.app` — a rebuild changes its code-signing fingerprint (cdhash) and voids the permission grant.*

## 日常使用 / Usage

- 正常打开 Copilot 就是中文，什么都不用管
  *Just open Copilot — it is in Chinese. Nothing else to do*
- 官方更新后等几分钟，收到「Copilot 汉化已应用」通知即已自动恢复汉化
  *After an official update, wait a few minutes; a "Copilot 汉化已应用" notification means the localization has been re-applied automatically*
- 若更新时应用正开着，watcher 会等应用退出后再处理（或等下一轮 30 分钟检查）
  *If the app is running when an update lands, the watcher defers until the app quits (or the next 30-minute check)*
- 运行日志：`~/copilot-zh-mac/plugin/plugin.log`
  *Log file: `~/copilot-zh-mac/plugin/plugin.log`*

## 工作原理 / How It Works

1. Copilot 桌面版是 Tauri 2 应用，前端 JS 以 brotli 压缩内嵌在主程序的资源表里；补丁器定位资源表（已知偏移优先，失败时用资源名指针反查，适配新版本）。
   *The Copilot desktop app is a Tauri 2 app; its frontend JS is brotli-compressed inside the main binary's resource table. The patcher locates the table (known offset first, reverse lookup by resource-name pointers as fallback for new versions).*
2. 解压每个文本资源 → 按词典替换字符串字面量（引号定界，避免误伤代码）→ 降质重压缩塞回原长度、零填充 → 更新资源表长度。
   *Each text resource is decompressed, string literals are replaced via the dictionary (quote-delimited, so code is not touched), then recompressed at lower quality to fit the original length, zero-padded, and the table entry is updated.*
3. 写回必须用「同目录新建文件 + `mv` 覆盖」的 rename 方式：直接覆写已签名应用的主程序会被 macOS 拒绝（`Operation not permitted`）。写回后做 ad-hoc 重签名。
   *Write-back uses a rename swap (create a new file in the same directory, then `mv` over): macOS refuses in-place overwrite of a signed app's main executable (`Operation not permitted`). The app is then ad-hoc re-signed.*
4. watcher（LaunchAgent）监控主程序文件变化：哈希等于已汉化版本就不动；等于备份的原版就直接打补丁；是新哈希（官方更新）就先更新原版备份再打补丁。
   *A LaunchAgent watcher monitors the main binary: if its hash matches the localized build, do nothing; if it matches the pristine backup, patch it; if it is a new hash (an official update), refresh the pristine backup first, then patch.*

更细的说明见 [`plugin/README.md`](plugin/README.md)。
*See [`plugin/README.md`](plugin/README.md) for details (Chinese).*

## 已知问题 / Known Issues

- **`Home` 永不翻译**：它是内部标识符（键盘键名 / 目录键），译成「主页」会让应用在启动、尤其是登录刷新阶段视图崩溃（错误页 + Reload 无效）。已用 `PATCH_DENY="Home"` 永久排除，定位过程见 `plugin/README.md`。
  *`Home` is never translated: it is an internal identifier (keyboard key / directory key). Translating it crashes the app's view at startup — especially during sign-in refresh. It is permanently excluded via `PATCH_DENY="Home"`.*
- 服务端下发的内容（推荐卡片介绍等）和代码拼接生成的文案不在覆盖范围内，会保持英文。
  *Server-delivered content (e.g. recommendation card descriptions) and strings assembled in code are out of scope and remain in English.*
- 5 个微型 bundle（共 16 处）因重压缩后塞不回原长度被跳过，不影响主要界面。
  *Five tiny bundles (16 replacements in total) are skipped because the recompressed data cannot fit the original length; the main UI is unaffected.*

## 卸载 / Uninstall

```sh
zsh ~/copilot-zh-mac/plugin/uninstall_plugin.sh
```

移除 watcher 并把主程序还原为备份的官方原版，GitHub 签名校验恢复通过。
*Removes the watcher and restores the backed-up official binary; GitHub signature verification passes again.*

## 文件结构 / Repository Layout

| 路径 / Path | 说明 / Description |
|---|---|
| `patch_full.py` | 补丁器（资源表定位、替换、重压缩回写）/ the patcher |
| `dict_merged.json` | 合并词典：精确 7,388 条 + 正则 183 条 / merged dictionary |
| `analyze_hits.py` | 排查工具：列出每个 bundle 命中的词条 / debugging tool |
| `plugin/plugin_apply.sh` | 应用引擎：哈希比对 → 备份 → 补丁 → 写回 → 重签名 / apply engine |
| `plugin/install_plugin.sh` | 一次性安装 / one-time installer |
| `plugin/uninstall_plugin.sh` | 卸载并还原原版 / uninstaller |
| `plugin/helper.applescript` | 辅助程序源码（持有「应用程序管理」授权）/ helper app source |

## 词典来源 / Dictionary Credits

词典合并自两个 Windows 版汉化项目的公开词典，在此致谢：
*The dictionary is merged from the public dictionaries of two Windows localization projects — thanks to:*

- [JR-LINK/GithubCopilotZhTool](https://github.com/JR-LINK/GithubCopilotZhTool)（优先采用 / preferred source）
- [a19353433291/copilot-zh](https://github.com/a19353433291/copilot-zh)

## 免责声明 / Disclaimer

非官方项目，与 GitHub 无关。本插件会修改 Copilot 应用二进制并重新签名（ad-hoc），可能影响应用的自动更新行为与官方支持范围；使用前请确认你理解并接受这一点，风险自担。官方更新后若汉化失效或应用异常，先运行卸载脚本还原原版再排查。

*Unofficial project, not affiliated with GitHub. This plugin modifies the Copilot app binary and re-signs it (ad-hoc), which may affect auto-update behavior and official support eligibility. Use at your own risk. If an official update breaks something, run the uninstaller to restore the pristine app first.*
