@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在啟動字幕簡轉繁 GUI 介面...
start /b uv run subtitle-s2t-gui
