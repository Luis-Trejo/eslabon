# Arranca el modo en vivo del front (D-033): relay local de solo lectura (feed IEX) + front de Vite.
# Uso (desde la raiz del repo):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\vivo\arrancar.ps1            # IEX en vivo
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\vivo\arrancar.ps1 -Prueba    # stream de prueba (FAKEPACA)
#   ... -SinFront   si el front ya esta corriendo (npm --prefix front run dev)
# Credenciales: variables de entorno ESLABON_ALPACA_KEY_ID/ESLABON_ALPACA_SECRET si existen; si no, SSM
# /eslabon/lab/alpaca/* con el perfil "default" de AWS. Nunca se imprimen ni se guardan en archivos.
# Horario IEX: 8:00-17:00 ET (6:00-15:00 CDMX), sesion regular 9:30-16:00 ET (7:30-14:00 CDMX), lunes a viernes.
# Uso personal: no compartir pantalla en vivo ni publicar el tablero.
param(
    [switch]$Prueba,
    [switch]$SinFront
)

$ErrorActionPreference = 'Stop'
$raiz = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $raiz '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'C:\Dev\radar-mercados\.venv\Scripts\python.exe' }
$env:PYTHONPATH = Join-Path $raiz 'src'

$argumentos = @((Join-Path $raiz 'scripts\vivo\relay.py'))
if ($Prueba) { $argumentos += '--prueba' }

if (-not $SinFront) {
    Write-Host 'Front: npm --prefix front run dev  ->  http://127.0.0.1:5180/  (ventana aparte)'
    Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile', '-Command', "npm --prefix `"$raiz\front`" run dev") -WorkingDirectory $raiz
}

Write-Host "Relay: $python $($argumentos -join ' ')  (Ctrl+C para salir)"
& $python @argumentos
