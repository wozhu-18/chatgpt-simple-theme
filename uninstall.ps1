$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$lnkPath = Join-Path $desktop '白龙 ChatGPT.lnk'

# Stop running theme launcher if active
Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like '*launcher.py*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

if (Test-Path -LiteralPath $lnkPath) {
    Remove-Item -LiteralPath $lnkPath -Force
    Write-Host "已移除桌面快捷方式：$lnkPath" -ForegroundColor Green
} else {
    Write-Host "桌面未找到「白龙 ChatGPT.lnk」，无需移除。" -ForegroundColor Yellow
}
Write-Host "本主题未修改 ChatGPT 官方程序，直接用原图标打开即可恢复官方原版。" -ForegroundColor Cyan
