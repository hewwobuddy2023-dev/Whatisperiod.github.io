param([string]$InputPath = 'input', [switch]$Neural)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Core = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Core)) { throw 'Run Setup.ps1 first.' }
$Resolved = (Resolve-Path -LiteralPath $InputPath).Path
& $Core analyze.py $Resolved --out results --grids grids.json
if ($LASTEXITCODE -ne 0) { throw 'Offline analysis had errors. See results\batch.json.' }
& $Core report.py results
if ($LASTEXITCODE -ne 0) { throw 'Report generation failed.' }
if ($Neural) {
    $D = Join-Path $PSScriptRoot '.demucs\Scripts\python.exe'
    $P = Join-Path $PSScriptRoot '.pitch\Scripts\python.exe'
    if (-not ((Test-Path $D) -and (Test-Path $P))) { throw 'Run Setup.ps1 -Neural first.' }
    $Files = if (Test-Path $Resolved -PathType Container) { Get-ChildItem -LiteralPath $Resolved -Recurse -File | Where-Object { $_.Extension -in '.wav','.mp3','.flac','.m4a','.ogg' -and $_.Name -notlike '._*' -and $_.FullName -notmatch '__MACOSX' } } else { Get-Item -LiteralPath $Resolved }
    foreach ($File in $Files) {
        & $Core neural.py $File.FullName --demucs-python $D --pitch-python $P
        if ($LASTEXITCODE -ne 0) { throw "Neural analysis failed for $($File.Name); earlier results preserved." }
    }
}
Write-Host 'Open results\index.html. Neural output (if requested): neural_results.'
