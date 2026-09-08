param([ValidateSet('desktop', 'startup', 'remove-startup')][string]$Kind = 'desktop')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$specialFolder = if ($Kind -eq 'desktop') { 'DesktopDirectory' } else { 'Startup' }
$destinationFolder = [Environment]::GetFolderPath($specialFolder)
if (-not $destinationFolder) { throw 'Windows could not resolve the shortcut folder.' }
$shortcutPath = Join-Path $destinationFolder 'JARVIS Desktop Assistant.lnk'
if ($Kind -eq 'remove-startup') {
    if (Test-Path -LiteralPath $shortcutPath) { Remove-Item -LiteralPath $shortcutPath }
    Write-Output 'JARVIS will no longer open at Windows sign-in.'
    exit 0
}
$pythonWindow = Join-Path $projectRoot '.venv\Scripts\pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonWindow)) {
    throw 'Run Start JARVIS.cmd first to set up the app environment.'
}
$shellObject = New-Object -ComObject WScript.Shell
$shortcut = $shellObject.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonWindow
$shortcut.Arguments = '"' + (Join-Path $projectRoot 'main.py') + '"'
$shortcut.WorkingDirectory = $projectRoot
$shortcut.Description = 'Open JARVIS desktop assistant'
$iconPath = Join-Path $projectRoot 'assets\jarvis.ico'
if (Test-Path -LiteralPath $iconPath) { $shortcut.IconLocation = $iconPath }
$shortcut.Save()
Write-Output "Shortcut saved: $shortcutPath"
