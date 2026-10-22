"""Registro de intentos en JSONL: append-only, hash estable y conteo de N por familia."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from eslabon.validacion import RegistroIntentos, hash_configuracion


def test_hash_estable_e_independiente_del_orden():
    assert hash_configuracion({"a": 1, "b": [1, 2]}) == hash_configuracion({"b": [1, 2], "a": 1})
    assert hash_configuracion({"a": 1}) != hash_configuracion({"a": 2})


def test_registrar_y_contar(tmp_path):
    reg = RegistroIntentos(tmp_path / "sub" / "intentos.jsonl")
    assert reg.contar() == 0 and reg.varianza_sharpes() is None
    fecha = datetime(2026, 10, 22, tzinfo=timezone.utc)
    reg.registrar("C1-trend", {"ventana": 200}, {"sharpe": 0.05}, hipotesis="C1", fecha=fecha)
    reg.registrar("C1-trend", {"ventana": 100}, {"sharpe": 0.02})
    reg.registrar("C1-trend", {"ventana": 100}, {"sharpe": 0.03}, notas="re-corrida")  # misma config
    reg.registrar("H-IA1", {"horizonte": 5}, {"sharpe": -0.01})
    assert reg.contar() == 3 and reg.contar(unicos=False) == 4
    assert reg.contar("C1-trend") == 2
    assert reg.contar_por_familia() == {"C1-trend": 2, "H-IA1": 1}
    assert reg.contar_por_familia(unicos=False) == {"C1-trend": 3, "H-IA1": 1}
    assert sorted(reg.sharpes("C1-trend").tolist()) == [0.03, 0.05]  # último valor por configuración
    assert reg.varianza_sharpes("C1-trend") == pytest.approx(0.0002)
    filas = reg.leer()
    assert filas[0]["fecha"].startswith("2026-10-22") and filas[0]["hipotesis"] == "C1"


def test_append_only_y_linea_corrupta(tmp_path):
    ruta = tmp_path / "intentos.jsonl"
    reg = RegistroIntentos(ruta)
    reg.registrar("F", {"x": 1}, {"sharpe": 0.1})
    RegistroIntentos(ruta).registrar("F", {"x": 2}, {"sharpe": 0.2})
    assert len(ruta.read_text(encoding="utf-8").splitlines()) == 2
    with ruta.open("a", encoding="utf-8") as f:
        f.write("{no es json\n")
    with pytest.raises(ValueError, match="corrupta"):
        reg.leer()
    with pytest.raises(ValueError):
        reg.registrar("", {}, {})
