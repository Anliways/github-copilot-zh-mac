#!/bin/zsh
# Copilot 汉化插件 · 卸载：移除 watcher，还原官方原版主程序
set -u
BASE="$HOME/copilot-zh-mac"
PLUGIN="$BASE/plugin"
STATE="$PLUGIN/state"
APP="/Applications/GitHub Copilot.app"
BIN="$APP/Contents/MacOS/github"
PLIST="$HOME/Library/LaunchAgents/com.anliways.copilotzh.plist"

launchctl unload "$PLIST" 2>/dev/null
rm -f "$PLIST"
echo "watcher 已移除"

osascript -e 'tell application "System Events" to if exists (processes where bundle identifier is "com.github.githubapp") then tell application id "com.github.githubapp" to quit' 2>/dev/null
sleep 1

CUR=$(shasum -a 256 "$BIN" | awk '{print $1}')
APPLIED=$(cat "$STATE/applied.sha" 2>/dev/null || echo none)
PRISTINE=$(cat "$STATE/pristine.sha" 2>/dev/null || echo none)
if [ "$CUR" = "$APPLIED" ] && [ -f "$STATE/pristine.bin" ]; then
  cp "$STATE/pristine.bin" "$BIN.zh-new" && chmod 755 "$BIN.zh-new" && mv -f "$BIN.zh-new" "$BIN"
  if codesign --verify --deep --strict "$APP" 2>/dev/null; then
    echo "已还原为官方原版（GitHub 签名校验通过）"
  else
    echo "主程序已还原，但签名校验未通过，请检查"
  fi
elif [ "$CUR" = "$PRISTINE" ]; then
  echo "当前已是原版，无需还原"
else
  echo "主程序与插件记录不符（可能官方已更新且插件未应用），未做改动"
fi
