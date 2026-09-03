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

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  🎉 subtitle-s2t 安裝成功！" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "可使用的指令："
Write-Host "  subtitle-s2t <檔案或資料夾>   (命令列簡繁轉換)"
Write-Host "  subtitle-s2t-gui              (啟動深色圖形介面)"
Write-Host ""
Write-Host "常用維護指令："
Write-Host "  更新：uv tool upgrade subtitle-s2t"
Write-Host "  移除：uv tool uninstall subtitle-s2t"
Write-Host "=========================================="
