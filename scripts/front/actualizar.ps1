# Actualizacion diaria del centro de mando: corre scripts/front/exportar.py con el .venv del repo
# (Athena solo SELECT, perfil default) y deja log en data/front/actualizar.log.
# La tarea programada de Windows la registra Kike (ver front/README.md, "Actualizacion diaria").
# Archivo solo ASCII a proposito: Windows PowerShell 5.1 lee los .ps1 sin BOM como ANSI.

param([string]$Python = '')

$ErrorActionPreference = 'Stop'
$Raiz = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $Python) { $Python = Join-Path $Raiz '.venv\Scripts\python.exe' }
$Exportador = Join-Path $Raiz 'scripts\front\exportar.py'
$DirLog = Join-Path $Raiz 'data\front'
$Log = Join-Path $DirLog 'actualizar.log'

New-Item -ItemType Directory -Force -Path $DirLog | Out-Null

function Escribir([string]$texto) {
    $linea = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $texto
    Add-Content -Path $Log -Value $linea -Encoding UTF8
}

Escribir '--- inicio exportacion ---'
if (-not (Test-Path $Python)) {
    Escribir "ERROR: no existe $Python (crea el .venv del repo)"
    exit 1
}

# La salida del exportador (cuadres incluidos) va completa al log. Se usa cmd para no envolver stderr en errores
# de PowerShell 5.1 (NativeCommandError) y conservar el codigo de salida real.
$env:PYTHONIOENCODING = 'utf-8'
$salida = & cmd /c "`"$Python`" -I `"$Exportador`" 2>&1"
$codigo = $LASTEXITCODE
foreach ($l in $salida) { Escribir "  $l" }

switch ($codigo) {
    0 { Escribir 'OK: datos publicados en front/public/datos' }
    2 { Escribir 'NO PUBLICADO: fallo un cuadre critico; se conservan los datos anteriores (ver data/front/ultimo_fallido.json)' }
    default { Escribir "ERROR: el exportador salio con codigo $codigo" }
}
Escribir '--- fin ---'
exit $codigo
