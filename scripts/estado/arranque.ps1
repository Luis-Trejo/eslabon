<#
.SYNOPSIS
  Arranque de sesion de Eslabon: imprime el estado del proyecto en <= 3 KB (tono factual, sin secretos).

.DESCRIPTION
  Pensado para el hook SessionStart de Claude Code (matcher startup|resume|clear|compact) y para
  correrse a mano. No repite CLAUDE.md ni NORTE.md completos (CLAUDE.md ya se carga solo).
  Solo lee archivos del repo y git; no toca AWS ni variables de entorno.

  Las literales de este script son ASCII a proposito: PowerShell 5.1 lee los .ps1 sin BOM como
  cp1252 y garbaria los acentos. El contenido con acentos sale de los archivos, leidos como UTF-8.

.PARAMETER Modo
  contexto (por defecto): imprime el estado.  humo: prueba de humo determinista (exit 1 si falla algo).

.PARAMETER Medir
  Imprime solo el tamano en bytes UTF-8 de la salida de contexto (para verificar el tope).

.PARAMETER TopeBytes
  Tope de la salida en bytes (3072 por defecto). Si se pasa, se recorta por el final y se avisa.

.EXAMPLE
  powershell -NoProfile -File scripts/estado/arranque.ps1
  powershell -NoProfile -File scripts/estado/arranque.ps1 -Medir
  powershell -NoProfile -File scripts/estado/arranque.ps1 -Modo humo
#>
[CmdletBinding()]
param(
  [ValidateSet('contexto', 'humo')] [string]$Modo = 'contexto',
  [switch]$Medir,
  [int]$TopeBytes = 3072
)

$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch {}

$Raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)   # scripts/estado -> raiz del repo
$Utf8 = New-Object System.Text.UTF8Encoding($false)

function Leer([string]$rel) {
  $p = Join-Path $Raiz $rel
  if (Test-Path -LiteralPath $p) { return @(Get-Content -LiteralPath $p -Encoding UTF8) }
  return @()
}

# Devuelve las lineas de una seccion "## <titulo>" hasta el siguiente "## ". $patron es regex.
function Seccion($lineas, [string]$patron) {
  $out = @(); $dentro = $false
  foreach ($l in $lineas) {
    if ($l -match '^## ') {
      if ($dentro) { break }
      if ($l -match ('^## ' + $patron)) { $dentro = $true }
      continue
    }
    if ($dentro) { $out += $l }
  }
  return $out
}

function Recortar([string]$s, [int]$n) {
  if ($null -eq $s) { return '' }
  $s = $s.Trim()
  if ($s.Length -gt $n) { return $s.Substring(0, $n - 3) + '...' }
  return $s
}

function Limpiar([string]$s) {
  # quita negritas de markdown y espacios dobles
  return (($s -replace '\*\*', '') -replace '\s{2,}', ' ').Trim()
}

# Ojo (medido 2026-10-22, PS 5.1 con stdout redirigido): "& git -C $Raiz @lista 2>$null" devolvia
# vacio y tardaba 12-14 s por llamada. Armar un solo arreglo y llamar git.exe sin splat tarda < 1 s.
function Git([string[]]$argumentos) {
  $todo = @('-C', $Raiz) + $argumentos
  try { return @(& git.exe $todo 2>$null) } catch { return @() }
}

# ---------------------------------------------------------------- modo humo
if ($Modo -eq 'humo') {
  $fallas = 0
  function Chequeo([string]$nombre, [bool]$ok, [string]$detalle) {
    $marca = if ($ok) { 'PASA ' } else { 'FALLA' }
    Write-Output ("[{0}] {1}{2}" -f $marca, $nombre, $(if ($detalle) { ' - ' + $detalle } else { '' }))
    if (-not $ok) { $script:fallas++ }
  }
  Chequeo 'archivos de estado' ((Test-Path (Join-Path $Raiz 'docs/NORTE.md')) -and (Test-Path (Join-Path $Raiz 'PROGRESS.md')) -and (Test-Path (Join-Path $Raiz 'docs/DECISIONES.md'))) ''
  $rj = Join-Path $Raiz 'estado/rebanadas.json'
  $jsonOk = $false
  if (Test-Path $rj) { try { $null = (Get-Content -LiteralPath $rj -Raw -Encoding UTF8 | ConvertFrom-Json); $jsonOk = $true } catch {} }
  Chequeo 'estado/rebanadas.json parsea' $jsonOk ''
  Chequeo 'CLAUDE.md <= 120 lineas' ((Leer 'CLAUDE.md').Count -le 120) ("{0} lineas" -f (Leer 'CLAUDE.md').Count)
  Chequeo 'PROGRESS.md <= 80 lineas' ((Leer 'PROGRESS.md').Count -le 80) ("{0} lineas" -f (Leer 'PROGRESS.md').Count)
  Chequeo 'docs/NORTE.md <= 60 lineas' ((Leer 'docs/NORTE.md').Count -le 60) ("{0} lineas" -f (Leer 'docs/NORTE.md').Count)
  $py = Join-Path $Raiz '.venv/Scripts/python.exe'
  Chequeo '.venv presente' (Test-Path $py) ''
  if (Test-Path $py) {
    $salida = & $py -I -m unittest discover -s (Join-Path $Raiz 'tests') 2>&1 | Out-String
    Chequeo 'unittest tests/' ($LASTEXITCODE -eq 0) ((($salida -split "`n") | Where-Object { $_ -match '^(Ran|OK|FAILED)' }) -join ' / ')
  }
  $tam = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $PSCommandPath -Medir
  Chequeo ("salida de contexto <= {0} bytes" -f $TopeBytes) ([int]$tam -le $TopeBytes) ("{0} bytes" -f $tam)
  if ($fallas -gt 0) { Write-Output ("HUMO: {0} falla(s). Arregla esto antes de trabajar en algo nuevo." -f $fallas); exit 1 }
  Write-Output 'HUMO: todo pasa.'
  exit 0
}

# ---------------------------------------------------------------- modo contexto
$L = New-Object System.Collections.Generic.List[string]
$ahora = (Get-Date).ToString('yyyy-MM-dd HH:mm')
$L.Add("ESLABON - estado al arrancar ($ahora hora de la PC). Resumen de archivos del repo; lee docs/NORTE.md completo antes de actuar.")

# Objetivo (NORTE, seccion "El objetivo", 3 lineas)
$norte = Leer 'docs/NORTE.md'
$obj = @(Seccion $norte 'El objetivo' | Where-Object { $_.Trim() -ne '' } | Select-Object -First 3)
$L.Add('')
$L.Add('## Objetivo (NORTE)')
foreach ($x in $obj) { $L.Add((Limpiar $x)) }

# PROGRESS: Estado actual + Proximo paso
$prog = Leer 'PROGRESS.md'
$estado = @(Seccion $prog 'Estado actual' | Where-Object { $_.Trim() -ne '' })
$prox = @(Seccion $prog 'Pr.ximo paso' | Where-Object { $_.Trim() -ne '' })
$L.Add('')
$L.Add('## Estado actual (PROGRESS)')
if ($estado.Count -eq 0) { $L.Add('(sin seccion "Estado actual" en PROGRESS.md: formato viejo, revisar)') }
foreach ($x in ($estado | Select-Object -First 5)) { $L.Add((Recortar (Limpiar $x) 120)) }
$L.Add('')
$L.Add('## Proximo paso (PROGRESS)')
if ($prox.Count -eq 0) { $L.Add('(sin seccion "Proximo paso" en PROGRESS.md)') }
$L.Add((Recortar (Limpiar (($prox | Select-Object -First 3) -join ' ')) 220))

# DECISIONES: ultimas 5 + propuestas pendientes
$dec = Leer 'docs/DECISIONES.md'
$filasD = @($dec | Where-Object { $_ -match '^\| D-\d+' } | Select-Object -First 5)
$L.Add('')
$L.Add('## Ultimas decisiones (DECISIONES)')
foreach ($f in $filasD) {
  $c = $f -split '\|'
  if ($c.Count -ge 5) { $L.Add((Recortar ("{0} {1} {2}: {3}" -f (Limpiar $c[1]), (Limpiar $c[2]), (Limpiar $c[3]), (Limpiar $c[4])) 105)) }
}
$pend = @($dec | Where-Object { ($_ -match '^\| P-') -and ($_ -match 'Pendiente') })
$L.Add(("Propuestas pendientes de Kike: {0}" -f $pend.Count))
foreach ($f in ($pend | Select-Object -First 4)) {
  $c = $f -split '\|'
  if ($c.Count -ge 5) { $L.Add((Recortar ("- {0}: {1}" -f (Limpiar $c[1]), (Limpiar $c[2])) 110)) }
}

# git (antes de rebanadas: si hay que recortar por el final, que se pierda una rebanada y no git)
$L.Add('')
$L.Add('## Git')
$rama = (Git @('rev-parse', '--abbrev-ref', 'HEAD')) -join ''
$st = @(Git @('status', '--short'))
$sinPushO = (Git @('rev-list', '--count', 'origin/main..HEAD')) -join ''
$sinPushG = (Git @('rev-list', '--count', 'github/main..HEAD')) -join ''
if (-not $sinPushO) { $sinPushO = '?' }; if (-not $sinPushG) { $sinPushG = '?' }
$L.Add(("Rama {0}; sin push: {1} a origin (CodeCommit), {2} a github. Sin commit: {3} ruta(s)." -f $rama, $sinPushO, $sinPushG, $st.Count))
if ($st.Count -gt 0) { $L.Add((Recortar ('  ' + (($st | Select-Object -First 8 | ForEach-Object { $_.Trim() }) -join ' | ')) 140)) }
foreach ($c in (Git @('log', '--oneline', '-3'))) { $L.Add((Recortar ('  ' + $c) 72)) }

# rebanadas.json: pendientes
$L.Add('')
$L.Add('## Rebanadas pendientes (estado/rebanadas.json)')
$rj = Join-Path $Raiz 'estado/rebanadas.json'
if (Test-Path $rj) {
  try {
    $j = Get-Content -LiteralPath $rj -Raw -Encoding UTF8 | ConvertFrom-Json
    $todos = @($j.elementos)
    $pendientes = @($todos | Where-Object { -not $_.pasa })
    $aprob = if ($j.aprobada_por_kike) { $j.aprobada_por_kike } else { 'NO (propuesta)' }
    $L.Add(("{0} de {1} pendientes; aprobada por Kike: {2}. Siguientes:" -f $pendientes.Count, $todos.Count, $aprob))
    foreach ($e in ($pendientes | Select-Object -First 4)) {
      $k = if ($e.necesita_de_kike) { ' [Kike: ' + (Recortar $e.necesita_de_kike 30) + ']' } else { '' }
      $L.Add((Recortar ("- {0} {1}" -f $e.id, $e.descripcion) (100 - $k.Length)) + $k)
    }
  } catch { $L.Add('(rebanadas.json no parsea: ' + (Recortar $_.Exception.Message 80) + ')') }
} else { $L.Add('(no existe estado/rebanadas.json)') }

# alertas
$al = @()
if ((Leer 'PROGRESS.md').Count -gt 80) { $al += 'PROGRESS.md pasa de 80 lineas (archivar en docs/bitacora/)' }
if ((Leer 'CLAUDE.md').Count -gt 120) { $al += 'CLAUDE.md pasa de 120 lineas' }
if ((@($dec | Where-Object { $_ -match '^\| D-\d+' })).Count -gt 60) { $al += 'DECISIONES.md pasa de 60 filas vivas' }
if (Test-Path (Join-Path $Raiz 'estado/ESCRITOR.lock')) { $al += 'estado/ESCRITOR.lock existe: otra sesion dice ser la escritora del estado' }
if ($al.Count -gt 0) { $L.Add(''); $L.Add('## Alertas'); foreach ($a in $al) { $L.Add('- ' + $a) } }

$L.Add('')
$L.Add('Antes de actuar: resumen de 3-5 lineas a Kike (objetivo, estado, proximo paso, que le toca a el, plan y como sabras que terminaste). Al cerrar: /cierre.')

# tope de tamano. Se mide con CRLF porque asi sale por stdout redirigido en Windows (medido:
# la captura real pesa 1 byte mas por linea que el texto unido con LF).
function Bytes([string]$s) { return $Utf8.GetByteCount(($s -replace "`r?`n", "`r`n") + "`r`n") }
$texto = ($L -join "`n")
$bytes = Bytes $texto
if ($bytes -gt $TopeBytes) {
  $marca = "`n[recortado al tope de $TopeBytes bytes; lee PROGRESS.md y DECISIONES.md completos]"
  $presu = $TopeBytes - (Bytes $marca)
  $lineas = [System.Collections.Generic.List[string]]($texto -split "`n")
  while (($lineas.Count -gt 1) -and ((Bytes ($lineas -join "`n")) -gt $presu)) { $lineas.RemoveAt($lineas.Count - 1) }
  $texto = ($lineas -join "`n") + $marca
  $bytes = Bytes $texto
}

if ($Medir) { Write-Output $bytes; exit 0 }
Write-Output $texto
exit 0
