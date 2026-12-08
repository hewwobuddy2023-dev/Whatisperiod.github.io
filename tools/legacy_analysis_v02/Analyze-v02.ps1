param([string]$InputPath='input',[string]$OutputPath='results_v02',[string]$TempoPriors='')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$Core=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if(-not(Test-Path $Core)){throw 'Run Setup-v02.ps1 first.'}
$Resolved=(Resolve-Path -LiteralPath $InputPath).Path
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'
$A=@('v02\engine.py',$Resolved,'--out',$OutputPath)
if($TempoPriors){$A+=@('--tempo-priors',$TempoPriors)}
& $Core @A
if($LASTEXITCODE -ne 0){throw 'Analysis had errors; inspect batch.json.'}
& $Core 'v02\report_v02.py' $OutputPath
if($LASTEXITCODE -ne 0){throw 'Report failed.'}
Write-Host "Open $OutputPath\index.html"
