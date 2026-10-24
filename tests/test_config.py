"""Los archivos de config/ los leen Lambdas, Terraform y scripts: JSON válido, UTF-8 sin BOM (PowerShell 5.1 lo mete
con Set-Content -Encoding utf8; pasó el 2026-10-24 con correcciones_precios.json)."""

import json
from pathlib import Path

import pytest

CONFIG = Path(__file__).resolve().parents[1] / "config"


@pytest.mark.parametrize("ruta", sorted(CONFIG.glob("*.json")), ids=lambda p: p.name)
def test_json_utf8_sin_bom(ruta):
    crudo = ruta.read_bytes()
    assert not crudo.startswith(b"\xef\xbb\xbf"), f"{ruta.name} tiene BOM"
    json.loads(crudo.decode("utf-8"))


def test_liberacion_cubre_solo_tickers_del_universo():
    universo = json.loads((CONFIG / "universo_etapa1.json").read_text(encoding="utf-8"))
    etfs = {e["ticker"] for e in universo["grupos"]["etf_referencia"]}
    liberados = json.loads((CONFIG / "liberacion_historia.json").read_text(encoding="utf-8"))["liberado_desde"]
    assert set(liberados) <= etfs
