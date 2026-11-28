#!/bin/zsh
# Copilot 汉化插件 · 应用引擎
# 用法: plugin_apply.sh [--watcher]
# 对比 /Applications 原版主程序哈希：
#   == applied.sha  → 已汉化，无操作
#   == pristine.sha → 直接打补丁
#   其他（官方更新）→ 先把新版存为 pristine 备份，再打补丁
set -u
MODE="${1:-manual}"
BASE="$HOME/copilot-zh-mac"
PLUGIN="$BASE/plugin"
STATE="$PLUGIN/state"
APP="/Applications/GitHub Copilot.app"
BIN="$APP/Contents/MacOS/github"
mkdir -p "$STATE"
LOG="$PLUGIN/plugin.log"
log() { echo "[$(date '+%F %T')] $*" >> "$LOG"; }

if ! mkdir "$STATE/lock" 2>/dev/null; then
  log "已有实例在运行，跳过 ($MODE)"
  exit 0
fi
trap 'rmdir "$STATE/lock"' EXIT

[ -f "$BIN" ] || { log "找不到原版主程序"; exit 1; }

CUR=$(shasum -a 256 "$BIN" | awk '{print $1}')
APPLIED=$(cat "$STATE/applied.sha" 2>/dev/null || echo none)
DICT_SHA=$(shasum -a 256 "$BASE/dict_merged.json" | awk '{print $1}')
APPLIED_DICT=$(cat "$STATE/applied_dict.sha" 2>/dev/null || echo none)
if [ "$CUR" = "$APPLIED" ]; then
  if [ "$DICT_SHA" = "$APPLIED_DICT" ]; then
    log "已是汉化状态，无操作 ($MODE)"
    exit 0
  fi
  log "词典已更新，基于 pristine 重新应用 ($MODE)"
fi

if pgrep -f "$BIN" >/dev/null 2>&1; then
  if [ "$MODE" = "--watcher" ]; then
    log "应用运行中，延后处理"
    exit 0
  fi
fi

if [ "$MODE" != "--watcher" ]; then
  osascript -e 'tell application "System Events" to if exists (processes where bundle identifier is "com.github.githubapp") then tell application id "com.github.githubapp" to quit' 2>/dev/null
  sleep 2
fi

PRISTINE=$(cat "$STATE/pristine.sha" 2>/dev/null || echo none)
# 注意：CUR == APPLIED 是词典更新后的重打，当前主程序是已打补丁的，绝不能存为 pristine
if [ "$CUR" != "$PRISTINE" ] && [ "$CUR" != "$APPLIED" ]; then
  log "检测到新主程序（官方更新？），更新 pristine 备份"
  cp "$BIN" "$STATE/pristine.bin"
  echo "$CUR" > "$STATE/pristine.sha"
fi

log "开始打补丁…"
cp "$STATE/pristine.bin" "$STATE/work.bin"
# PATCH_DENY: 个别字面量是程序内部标识符而非界面文案，翻了会让应用在启动/登录
# 阶段崩溃（2026-11-28 二分实测: "Home" 是键名/目录键，译成「主页」必崩）。
# 名单只增不减，除非逐个验证过。
export PATCH_DENY="Home,**Changes requested**,Add account,Automation link copied,Bar chart,Clear unavailable,Couldn't copy keybindings.,Couldn't reload skills,Couldn't reload skills.,Couldn’t detach session,Critique pass,Dark,Default,Draft pass,Fix pass,Follow-up pass,Image copied,Keybindings copied,Latest used,Learn more,Light,Line chart,Main pass,New dashboard created.,No changed keybindings,No settings imported,Nothing to copy.,Panel request expired.,Project link copied,Restarting project…,Resuming interrupted work.,Review pass,Review verdicts,Revision pass,Scheduled prompt,Send to project,Session archive unavailable:,Session link copied,System,Unknown canvas color.,Unknown canvas icon.,Upgrade plan,applied fixes,applying fixes,calculating size...,changes requested,request changes,reviewed the draft,reviewing the draft,ship it"
export PATCH_SKIP="gemoji,extensionHelpers,WebViewDiagnosticsView,interactive-,crashReporting,skill-mentions,handlers-,cloudProjectsStore,launch-,vendor-elk,beautifulMermaid,takeoffProposalsApi,tauri-compat,path-BlL490zE,saveDiagnosticsSnapshot,enterprise-validate-url,attachment-staging,nativeGuest,schemas-,vendor-react,swift-,terminalSettingsStore,a11ySettingsStore,readiness-,helpers-Dpun0veK,gnuplot,diff-woXpYk,mbox-,catppuccin,stylus-,voiceIntroScript,log-BNLmms1o,4UF3HTLV,webidl-,github-host,poimandres,vendor-markdown,tokyo-night,widgetSearch,terminal-session,rose-pine,mermaidPreviewSizeCache,dist-CQbrpyGl,vendor-dompurify,shellscript-,2DXBBFLN,Q3IYVLG5,E4RJ7UJB,GY35JXOZ,event-CFjCV73k"
if ! python3 -u "$BASE/patch_full.py" "$STATE/work.bin" "$BASE/dict_merged.json" >> "$LOG" 2>&1; then
  log "补丁失败，原版保持不动"
  exit 1
fi
# 写回用 rename 替换：直接覆写已签名主程序会被 macOS 拦（Operation not permitted），
# 同目录新建临时文件再 mv 覆盖则可以（2026-11-28 实测）
if ! cp "$STATE/work.bin" "$BIN.zh-new"; then
  log "暂存新主程序失败"
  exit 1
fi
chmod 755 "$BIN.zh-new"
if ! mv -f "$BIN.zh-new" "$BIN"; then
  log "替换主程序失败"
  exit 1
fi
xattr -dr com.apple.quarantine "$APP" 2>/dev/null
if ! codesign --force --deep --sign - "$APP" >> "$LOG" 2>&1; then
  log "重签名失败"
  exit 1
fi
shasum -a 256 "$BIN" | awk '{print $1}' > "$STATE/applied.sha"
echo "$DICT_SHA" > "$STATE/applied_dict.sha"
/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$APP/Contents/Info.plist" 2>/dev/null > "$STATE/version.txt" || true
rm -rf "$HOME/Library/Caches/com.github.githubapp" "$HOME/Library/WebKit/com.github.githubapp"
log "汉化应用完成（版本 $(cat "$STATE/version.txt" 2>/dev/null)）"
osascript -e 'display notification "Copilot 汉化已应用" with title "Copilot 汉化插件"' 2>/dev/null

if [ "$MODE" != "--watcher" ]; then
  nohup "$BIN" >/dev/null 2>&1 &
  log "已启动应用"
fi
exit 0
