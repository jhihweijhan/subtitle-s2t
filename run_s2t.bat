@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在處理字幕...
uv run subtitle-s2t %*

echo 處理完成！
pause
