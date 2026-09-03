# subtitle-s2t 一鍵安裝腳本 (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  開始安裝 subtitle-s2t 字幕簡轉繁工具" -ForegroundColor Cyan
Write-Host "=========================================="

# 尋找 uv
$uvCmd = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uvCmd) {
    Write-Host "未偵測到 uv，正在自動為您安裝 uv..." -ForegroundColor Yellow
    irm https://astral.sh/uv/install.ps1 | iex
    $env:Path = "$env:USERPROFILE\.local\bin;$env:USERPROFILE\.cargo\bin;$env:Path"
    $uvCmd = Get-Command uv -ErrorAction SilentlyContinue
    if (-not $uvCmd) {
        Write-Error "uv 安裝完成但未能在當前環境載入，請重新開啟 PowerShell 後再試。"
        exit 1
    }
}

Write-Host "正在安裝 subtitle-s2t..." -ForegroundColor Green
& uv tool install --force git+https://github.com/OfficeWorkTools/subtitle-s2t.git

Write-Host "正在配置桌面與開始功能表捷徑圖示..." -ForegroundColor Yellow

# 準備圖示存放路徑
$appDataDir = "$env:APPDATA\subtitle-s2t"
if (-not (Test-Path $appDataDir)) {
    New-Item -ItemType Directory -Path $appDataDir -Force | Out-Null
}

$iconPath = "$appDataDir\icon.ico"
$rawIconUrl = "https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/subtitle_s2t/assets/icon.ico"
try {
    Invoke-WebRequest -Uri $rawIconUrl -OutFile $iconPath -UseBasicParsing -TimeoutSec 10
} catch {
    Write-Host "下載圖示時發生小問題，將使用預設圖示。" -ForegroundColor DarkGray
}

$guiExe = "$env:USERPROFILE\.local\bin\subtitle-s2t-gui.exe"
$WshShell = New-Object -ComObject WScript.Shell

# 1. 建立桌面捷徑
$desktopShortcutPath = "$env:USERPROFILE\Desktop\Subtitle S2T.lnk"
$desktopShortcut = $WshShell.CreateShortcut($desktopShortcutPath)
$desktopShortcut.TargetPath = $guiExe
if (Test-Path $iconPath) {
    $desktopShortcut.IconLocation = $iconPath
}
$desktopShortcut.Description = "智能字幕簡繁轉換工具 (支援 .srt 與 .ass)"
$desktopShortcut.WorkingDirectory = "$env:USERPROFILE"
$desktopShortcut.Save()

# 2. 建立開始功能表捷徑
$startMenuDir = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs"
$startShortcutPath = "$startMenuDir\Subtitle S2T.lnk"
$startShortcut = $WshShell.CreateShortcut($startShortcutPath)
$startShortcut.TargetPath = $guiExe
if (Test-Path $iconPath) {
    $startShortcut.IconLocation = $iconPath
}
$startShortcut.Description = "智能字幕簡繁轉換工具 (支援 .srt 與 .ass)"
$startShortcut.WorkingDirectory = "$env:USERPROFILE"
$startShortcut.Save()

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  🎉 subtitle-s2t 安裝成功！" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "已為您建立應用程式捷徑與圖示：" -ForegroundColor Yellow
Write-Host "  - 桌面捷徑：Subtitle S2T" -ForegroundColor Gray
Write-Host "  - 開始功能表：Subtitle S2T" -ForegroundColor Gray
Write-Host ""
Write-Host "可使用的命令列指令："
Write-Host "  subtitle-s2t <檔案或資料夾>   (命令列簡繁轉換)"
Write-Host "  subtitle-s2t-gui              (啟動深色圖形介面)"
Write-Host ""
Write-Host "常用維護指令："
Write-Host "  更新：uv tool upgrade subtitle-s2t"
Write-Host "  移除：uv tool uninstall subtitle-s2t"
Write-Host "=========================================="
