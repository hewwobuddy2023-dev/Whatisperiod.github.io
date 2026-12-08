param([switch]$Neural)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
function Step([string]$Exe,[string[]]$ArgsList){ & $Exe @ArgsList; if($LASTEXITCODE -ne 0){ throw "Failed: $Exe $ArgsList" } }
& "$PSScriptRoot\Setup.ps1"
$Core=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'
Step $Core @('v02\benchmark.py')
Step $Core @('v02\stress.py')
if($Neural){
 foreach($name in @('.beat','.pitch','.demucs')){ Step 'py' @('-3.10','-m','venv',$name) }
 $Beat=Join-Path $PSScriptRoot '.beat\Scripts\python.exe'
 $Pitch=Join-Path $PSScriptRoot '.pitch\Scripts\python.exe'
 $Demucs=Join-Path $PSScriptRoot '.demucs\Scripts\python.exe'
 foreach($exe in @($Beat,$Demucs)){ Step $exe @('-m','pip','install','torch==2.5.1','torchaudio==2.5.1','--index-url','https://download.pytorch.org/whl/cpu') }
 Step $Beat @('-m','pip','install','beat-this','numpy<2')
 Step $Pitch @('-m','pip','install','basic-pitch','onnxruntime','numpy<2')
 Step $Demucs @('-m','pip','install','demucs==4.0.1','numpy<2')
 Step (Join-Path $PSScriptRoot '.beat\Scripts\beat_this.exe') @('--help')
 Step (Join-Path $PSScriptRoot '.pitch\Scripts\basic-pitch.exe') @('--help')
 Step $Demucs @('-m','demucs','--help')
 Write-Host 'Neural packages installed; checkpoints may download at first pilot. Inference is NOT validated yet.'
}
Write-Host 'Setup complete. Run Analyze-v02.ps1.'
