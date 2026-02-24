@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在處理字幕...
python subtitle_s2t.py %*

echo 處理完成！
pause
