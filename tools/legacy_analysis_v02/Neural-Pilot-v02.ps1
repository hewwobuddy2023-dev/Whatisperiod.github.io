param([string]$InputPath='v02\evidence\synthetic_pilot.wav',[switch]$BeatOnly,[switch]$PitchOnly,[switch]$DemucsOnly)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$Core=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$Resolved=(Resolve-Path -LiteralPath $InputPath).Path
$A=@('v02\neural_pilot.py',$Resolved)
$All=-not($BeatOnly -or $PitchOnly -or $DemucsOnly)
if($All -or $BeatOnly){$A+=@('--beat-exe',(Join-Path $PSScriptRoot '.beat\Scripts\beat_this.exe'))}
if($All -or $PitchOnly){$A+=@('--pitch-exe',(Join-Path $PSScriptRoot '.pitch\Scripts\basic-pitch.exe'))}
if($All -or $DemucsOnly){$A+=@('--demucs-python',(Join-Path $PSScriptRoot '.demucs\Scripts\python.exe'))}
& $Core @A
if($LASTEXITCODE -ne 0){throw 'Neural pilot incomplete. See status.json and stage logs; successful stages preserved.'}
