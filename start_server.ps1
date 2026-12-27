$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $projectDir ".venv\Scripts\python.exe"
$requirements = Join-Path $projectDir "requirements.txt"

if (-not (Test-Path $venvPython)) {
    Write-Error "Virtual environment not found at $venvPython. Create it first with: py -m venv .venv"
    exit 1
}

if (Test-Path $requirements) {
    & $venvPython -m pip install -r $requirements | Out-Null
}

& $venvPython -m src.web_ui
