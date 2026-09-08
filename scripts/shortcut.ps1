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
$launcherPath = Join-Path $projectRoot 'Start JARVIS.cmd'
if (-not (Test-Path -LiteralPath $launcherPath)) {
    throw 'Start JARVIS.cmd is missing from the project folder.'
}
$shellObject = New-Object -ComObject WScript.Shell
$shortcut = $shellObject.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcherPath
$shortcut.Arguments = ''
# Explorer owns this hotkey, so it also works when JARVIS is closed.
$shortcut.Hotkey = if ($Kind -eq 'desktop') { 'ALT+J' } else { '' }
$shortcut.WorkingDirectory = $projectRoot
$shortcut.Description = 'Set up missing voice files and open JARVIS desktop assistant'
$iconPath = Join-Path $projectRoot 'assets\jarvis.ico'
if (Test-Path -LiteralPath $iconPath) { $shortcut.IconLocation = $iconPath }
$shortcut.Save()
Write-Output "Shortcut saved: $shortcutPath"
if ($Kind -eq 'desktop') { Write-Output 'Alt+J opens or shows JARVIS.' }
