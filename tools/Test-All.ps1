param([switch]$Full, [string]$Epub)
$ErrorActionPreference = 'Stop'
$Python = Get-Command python -ErrorAction Stop
$Arguments = @((Join-Path $PSScriptRoot 'test-all.py'))
if ($Full) { $Arguments += '--full' }
if ($Epub) { $Arguments += @('--epub', (Resolve-Path $Epub).Path) }
& $Python.Source @Arguments
exit $LASTEXITCODE
