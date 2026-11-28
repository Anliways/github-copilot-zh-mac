-- Copilot 汉化插件 · 辅助程序
-- 唯一职责：以本应用的身份运行 plugin_apply.sh --watcher
-- macOS「应用程序管理」权限按应用授予，本辅助程序获得授权后，
-- watcher 才能改 /Applications 里的 Copilot（2026-11-28 实测：
-- 终端上下文可以、裸 LaunchAgent 上下文不行）
on run
	set applyScript to (system attribute "HOME") & "/copilot-zh-mac/plugin/plugin_apply.sh"
	try
		do shell script "/bin/zsh " & quoted form of applyScript & " --watcher"
	end try
end run
