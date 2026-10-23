"""Construye la carpeta de la capa `eslabon-silver-deps` (exchange_calendars y sus dependencias puras).

    C:\\Dev\\radar-mercados\\.venv\\Scripts\\python.exe -I scripts\\empaquetar\\capa_silver.py

- Descarga wheels para Linux arm64 / CPython 3.12 (`--platform manylinux2014_aarch64 --only-binary=:all:`), con
  versiones fijas y `--require-hashes` (infra/lab/requirements-capa-silver.txt). Todos son `py3-none-any`.
- Instala en `infra/lab/build/capa-silver/python/` (ignorado por git) sin compilar `.pyc`. Terraform la comprime
  con `archive_file` (modo y fechas fijas): mismo contenido -> mismo hash -> no redepliega.
- Hay que correrlo **antes** de `terraform plan` (si la carpeta no existe, el plan falla con un error claro).
- Imprime el tamaño descomprimido para vigilar el límite de 250 MB (capa administrada ~192 MB + esta).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
REQ = RAIZ / "infra" / "lab" / "requirements-capa-silver.txt"
DESTINO = RAIZ / "infra" / "lab" / "build" / "capa-silver"


def main() -> int:
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    objetivo = DESTINO / "python"
    objetivo.mkdir(parents=True)
    cmd = [
        sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
        "--platform", "manylinux2014_aarch64", "--implementation", "cp", "--python-version", "3.12",
        "--only-binary=:all:", "--no-deps", "--no-compile", "--require-hashes",
        "--target", str(objetivo), "-r", str(REQ),
    ]
    subprocess.run(cmd, check=True)
    # Quitar lo que cambia entre builds o no hace falta en Lambda.
    shutil.rmtree(objetivo / "bin", ignore_errors=True)  # scripts de consola con la ruta local de Python
    for p in list(objetivo.rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)
    for p in objetivo.glob("*.dist-info/RECORD"):
        p.unlink()
    for p in objetivo.glob("*.dist-info/INSTALLER"):
        p.unlink()
    for p in objetivo.glob("*.dist-info/direct_url.json"):
        p.unlink()
    total = sum(f.stat().st_size for f in objetivo.rglob("*") if f.is_file())
    archivos = sum(1 for f in objetivo.rglob("*") if f.is_file())
    print(f"capa-silver: {archivos} archivos, {total / 1e6:.2f} MB descomprimidos en {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
