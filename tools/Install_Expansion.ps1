param([string]$Root = (Join-Path $HOME 'Documents\MusicProduction'))
$ErrorActionPreference='Stop'
$src=Join-Path $PSScriptRoot 'Perreo_Expansion_02'
if (!(Test-Path -LiteralPath (Join-Path $src 'manifest.json'))) { throw 'Extract the whole ZIP before running this installer.' }
$dest=Join-Path $Root 'Perreo_Expansion_02'
# Never modify the old library. Refuse conflicts rather than overwrite even within new kit.
$manifest=Get-Content -LiteralPath (Join-Path $src 'manifest.json') -Raw | ConvertFrom-Json
foreach($r in $manifest){
    $s=Join-Path $src $r.file; $p=Join-Path $dest $r.file
    if ((Get-FileHash -LiteralPath $s -Algorithm SHA256).Hash -ne $r.sha256) {throw "Invalid source file $s"}
    if ((Test-Path -LiteralPath $p) -and ((Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $r.sha256)){throw "Existing different file; no files copied: $p"}
}
foreach($r in $manifest){$s=Join-Path $src $r.file;$p=Join-Path $dest $r.file;if (!(Test-Path -LiteralPath $p)){New-Item -ItemType Directory -Force -Path (Split-Path $p) | Out-Null; Copy-Item -LiteralPath $s -Destination $p}}
foreach($name in @('manifest.json','manifest.csv','qa.json')){$s=Join-Path $src $name;$p=Join-Path $dest $name;if (!(Test-Path -LiteralPath $p)){Copy-Item -LiteralPath $s -Destination $p}}
Write-Host "Expansion ready: $dest. Original library was not touched. Add this folder to FL Studio Browser extra search folders."
