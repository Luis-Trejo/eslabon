<#
.SYNOPSIS
  Hook Stop de Claude Code (no bloqueante): recuerda el ritual de cierre si hay trabajo sin commit
  y PROGRESS.md no se toco.

.DESCRIPTION
  Lee el JSON del hook por stdin. Si stop_hook_active es true, sale en silencio (evita ciclos).
  Si hay cambios sin commit en src/, infra/, docs/, scripts/, estado/, tests/ o CLAUDE.md y
  PROGRESS.md no aparece modificado, devuelve {"systemMessage": "..."} (aviso para Kike; no entra
  al contexto de Claude). Para que no moleste en cada turno, se acalla 30 minutos despues de avisar
  (marca de tiempo en %TEMP%). Para volverlo bloqueante en modo autonomo: cambiar systemMessage por
  {"decision":"block","reason":"..."} (ver docs/MOTOR-DE-MEJORA.md seccion 5.4).
  Literales en ASCII a proposito (PowerShell 5.1 sin BOM).
#>
[CmdletBinding()]
param(
  [int]$MinutosSilencio = 30,
  [switch]$Probar   # ignora el silencio y la condicion de PROGRESS.md: sirve para ver el mensaje
)

$ErrorActionPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch {}
$Raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

$entrada = ''
try { $entrada = [Console]::In.ReadToEnd() } catch {}
if ($entrada -match '"stop_hook_active"\s*:\s*true') { exit 0 }

$marca = Join-Path $env:TEMP 'eslabon-recordatorio-cierre.txt'
if ((Test-Path $marca) -and -not $Probar) {
  $ultima = (Get-Item $marca).LastWriteTime
  if (((Get-Date) - $ultima).TotalMinutes -lt $MinutosSilencio) { exit 0 }
}

# Mismo patron que arranque.ps1: un solo arreglo y git.exe sin splat (ver nota ahi).
function Git([string[]]$argumentos) {
  $todo = @('-C', $Raiz) + $argumentos
  try { return @(& git.exe $todo 2>$null) } catch { return @() }
}

$st = @(Git @('status', '--short'))
if ($st.Count -eq 0) { exit 0 }

$cambios = @($st | Where-Object { $_ -match '^.{2} (src/|infra/|docs/|scripts/|estado/|tests/|CLAUDE\.md)' })
$progress = @($st | Where-Object { $_ -match 'PROGRESS\.md' })
$sinPush = (Git @('rev-list', '--count', 'origin/main..HEAD')) -join ''

if ($cambios.Count -gt 0 -and ($progress.Count -eq 0 -or $Probar)) {
  $msg = "Eslabon: {0} cambio(s) sin commit en src/infra/docs/scripts/estado y PROGRESS.md sin actualizar" -f $cambios.Count
  if ($sinPush -and $sinPush -ne '0') { $msg += ("; {0} commit(s) sin push a origin" -f $sinPush) }
  $msg += '. Ritual: /cierre (verificar con evidencia, rebanadas.json, PROGRESS, DECISIONES, commit, push).'
  Set-Content -LiteralPath $marca -Value (Get-Date).ToString('s') -Encoding ASCII
  Write-Output ((@{ systemMessage = $msg }) | ConvertTo-Json -Compress)
}
exit 0
