param([switch]$Full, [string]$Epub, [string]$Archive)
$ErrorActionPreference = 'Stop'
$Python = Get-Command python -ErrorAction Stop
$Arguments = @((Join-Path $PSScriptRoot 'test-all.py'))
if ($Full) { $Arguments += '--full' }
if ($Epub) { $Arguments += @('--epub', (Resolve-Path $Epub).Path) }
if ($Archive) { $Arguments += @('--archive', (Resolve-Path $Archive).Path) }
& $Python.Source @Arguments
exit $LASTEXITCODE
