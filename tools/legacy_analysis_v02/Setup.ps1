param([switch]$Neural)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Step([string]$Exe, [string[]]$ArgsList) {
    & $Exe @ArgsList
    if ($LASTEXITCODE -ne 0) { throw "Failed: $Exe $ArgsList" }
}
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Install Python 3.10 (64-bit) from python.org with the Windows launcher.' }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw 'FFmpeg not on PATH. Install it and reopen PowerShell.' }
Step 'py' @('-3.10','-m','venv','.venv')
$Core = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
Step $Core @('-m','pip','install','-r','requirements.txt')
Step $Core @('test_lab.py')
if ($Neural) {
    Step 'py' @('-3.10','-m','venv','.demucs')
    Step 'py' @('-3.10','-m','venv','.pitch')
    $D = Join-Path $PSScriptRoot '.demucs\Scripts\python.exe'
    $P = Join-Path $PSScriptRoot '.pitch\Scripts\python.exe'
    Step $D @('-m','pip','install','torch==2.5.1','torchaudio==2.5.1','--index-url','https://download.pytorch.org/whl/cpu')
    Step $D @('-m','pip','install','demucs==4.0.1','numpy<2')
    Step $P @('-m','pip','install','basic-pitch','numpy<2','onnxruntime')
    Step $D @('-c','from demucs.pretrained import get_model; print(get_model("htdemucs").sources)')
    Step $P @('-m','basic_pitch.predict','--help')
}
New-Item -ItemType Directory -Force -Path 'input' | Out-Null
Write-Host 'Setup completed. Run Analyze.ps1.'
