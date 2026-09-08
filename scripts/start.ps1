# ExecutionPolicy is bypassed only for this launcher process, never changed globally.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$launchArguments = $args
$interpreterPath = $null
try {
    $existingInterpreter = Join-Path $projectRoot '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $existingInterpreter) {
        $interpreterPath = $existingInterpreter
    }
    if (-not $interpreterPath -and (Get-Command py.exe -ErrorAction SilentlyContinue)) {
        foreach ($pythonVersion in @('3.12', '3.11', '3.13')) {
            try {
                $candidatePath = & py.exe "-$pythonVersion" -c 'import sys; print(sys.executable)' 2>$null
            } catch {
                continue
            }
            if ($LASTEXITCODE -eq 0 -and $candidatePath -and (Test-Path -LiteralPath $candidatePath)) {
                $interpreterPath = $candidatePath
                break
            }
        }
    }
    if (-not $interpreterPath -and (Get-Command python.exe -ErrorAction SilentlyContinue)) {
        $interpreterPath = (Get-Command python.exe).Source
    }
    if (-not $interpreterPath) {
        Write-Host 'Install Python 3.11, 3.12, or 3.13 from https://www.python.org/downloads/windows/.'
        Write-Host 'Select Add python.exe to PATH during installation, then run Start JARVIS.cmd again.'
        exit 1
    }
    & $interpreterPath (Join-Path $projectRoot 'bootstrap.py') @launchArguments
    exit $LASTEXITCODE
} catch {
    Write-Host "JARVIS startup failed: $($_.Exception.Message)"
    exit 1
}
