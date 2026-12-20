$ErrorActionPreference = 'Stop'
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Locate real pythonw.exe (avoiding Store stub)
$realPythonw = & python -c "import sys, pathlib; print(pathlib.Path(sys.executable).with_name('pythonw.exe'))" 2>$null
if (-not $realPythonw -or -not (Test-Path -LiteralPath $realPythonw)) {
    throw "未找到 Python 3.10+ 对应的 pythonw.exe，请先安装 Python（https://www.python.org/）。"
}

$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$lnkPath = Join-Path $desktop '白龙 ChatGPT.lnk'
$wsh = New-Object -ComObject WScript.Shell
$lnk = $wsh.CreateShortcut($lnkPath)
$lnk.TargetPath = $realPythonw.Trim()
$lnk.Arguments = "-B `"$baseDir\launcher.py`""
$lnk.WorkingDirectory = $baseDir
$lnk.Description = '专为 ChatGPT 设计的简单主题（白龙娘）'
$lnk.Save()

Write-Host "安装完成！已在桌面创建快捷方式：$lnkPath" -ForegroundColor Green
Write-Host "以后直接双击桌面上的「白龙 ChatGPT」即可带主题启动。" -ForegroundColor Cyan
