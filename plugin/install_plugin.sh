#!/bin/zsh
# Copilot 汉化插件 · 一次性安装（最终架构，与 2026-11-28 实装一致）
# 备份原版 → 构建辅助程序 CopilotZhHelper → 安装 watcher(LaunchAgent) → 首次原地应用
# 注意: CopilotZhHelper.app 不要重复构建——重编会改变其 cdhash，
#       系统设置里给它的「应用程序管理」授权会失效，需要重新授权。
set -eu
BASE="$HOME/copilot-zh-mac"
PLUGIN="$BASE/plugin"
STATE="$PLUGIN/state"
APP="/Applications/GitHub Copilot.app"
BIN="$APP/Contents/MacOS/github"
HELPER="$PLUGIN/CopilotZhHelper.app"
PLIST="$HOME/Library/LaunchAgents/com.anliways.copilotzh.plist"
mkdir -p "$STATE" "$HOME/Library/LaunchAgents"

echo "== 检查原版完整性 =="
if codesign --verify --deep --strict "$APP" 2>/dev/null; then
  echo "原版签名完好（GitHub 官方签名）"
else
  echo "警告: 原版签名校验未通过，可能已被修改；仍以当前状态作为 pristine 备份"
fi

echo "== 备份原版主程序 =="
cp "$BIN" "$STATE/pristine.bin"
shasum -a 256 "$BIN" | awk '{print $1}' > "$STATE/pristine.sha"
rm -f "$STATE/applied.sha"

echo "== 构建辅助程序（仅首次） =="
if [ ! -d "$HELPER" ]; then
  osacompile -o "$HELPER" "$PLUGIN/helper.applescript"
  echo "已构建 $HELPER"
else
  echo "辅助程序已存在，跳过构建（保住已有授权）"
fi

echo "== 安装 watcher (LaunchAgent) =="
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.anliways.copilotzh</string>
  <key>ProgramArguments</key>
  <array><string>$HELPER/Contents/MacOS/applet</string></array>
  <key>WatchPaths</key>
  <array><string>$BIN</string></array>
  <key>StartInterval</key><integer>1800</integer>
  <key>RunAtLoad</key><false/>
  <key>StandardOutPath</key><string>$PLUGIN/launchd.out.log</string>
  <key>StandardErrorPath</key><string>$PLUGIN/launchd.err.log</string>
</dict>
</plist>
EOF
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "watcher 已加载: $PLIST"

echo ""
echo "== 还差一步人工授权（只需一次） =="
echo "系统设置 → 隐私与安全性 → 应用程序管理 → 给 CopilotZhHelper 打开开关"
echo "（列表里没有就点 + ，选 $HELPER）"
open "x-apple.systempreferences:com.apple.preference.security?Privacy_AppManagement"
read "?授权完成后按回车继续首次应用…"

echo "== 首次应用汉化 =="
launchctl kickstart -k "gui/$(id -u)/com.anliways.copilotzh"
echo "已触发，进度看 $PLUGIN/plugin.log（出现「汉化应用完成」即成功）"
