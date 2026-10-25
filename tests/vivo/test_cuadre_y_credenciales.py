"""Cuadre del vivo contra silver (scripts/vivo/cuadre_vivo.py) y credenciales locales (entorno primero, SSM por CLI)."""

import importlib.util
import json
import types
from pathlib import Path

import pytest

from eslabon.conectores.comun.credenciales import SinCredenciales
from eslabon.vivo import credenciales_locales as cl

RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("cuadre_vivo", RAIZ / "scripts" / "vivo" / "cuadre_vivo.py")
cv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv)


def test_cuadre_por_ticker_con_prioridad_ultimo_1600():
    registro = {"dia": "2026-10-23", "tickers": {
        "SPY": {"dailyBar_c": 759.83},
        "TSM": {"ultimo_1600": {"p": 418.37, "t": "2026-10-23T19:59:59Z"}, "dailyBar_c": 418.0},
        "ARTY": {"ultimo_1600": {"p": 68.94, "t": "2026-10-23T19:58:00Z"}},
        "SOLO": {"dailyBar_c": 10.0},
    }}
    silver = [{"fuente": "alpaca", "ticker": "SPY", "cierre": "759.9"}, {"fuente": "tiingo", "ticker": "SPY", "cierre": "1"},
              {"fuente": "alpaca", "ticker": "TSM", "cierre": "418.37"}, {"fuente": "tiingo", "ticker": "ARTY", "cierre": "69.03"}]
    r = cv.cuadrar(registro, silver)
    por = {d["ticker"]: d for d in r["detalle"]}
    assert r["filas"] == 3 and r["sinPar"] == ["SOLO"]
    assert por["TSM"]["difPct"] == 0 and por["TSM"]["origen"] == "ultimo_1600"
    assert por["SPY"]["origen"] == "dailyBar_c" and por["SPY"]["oficial"] == 759.9  # alpaca manda sobre tiingo
    assert r["difMaxTicker"] == "ARTY" and r["difMaxPct"] == pytest.approx(0.1304, abs=1e-4)
    assert r["dentro0.1Pct"] == pytest.approx(66.7) and r["dentro0.5Pct"] == 100.0


def test_credenciales_entorno_primero_sin_tocar_ssm():
    class SsmQueFalla:
        def get_parameters(self, **kw):
            raise AssertionError("no debía ir a SSM")

    s = cl.credenciales_alpaca({"ESLABON_ALPACA_KEY_ID": "KID9", "ESLABON_ALPACA_SECRET": "SEC9"}, cliente_ssm=SsmQueFalla())
    assert s == {"key_id": "KID9", "secret": "SEC9"} and "KID9" not in repr(s) and "SEC9" not in str(s)


def test_credenciales_ssm_por_cli_perfil_default_sin_filtrar_valores():
    llamadas = []

    def ejecutar(cmd, **kw):
        llamadas.append(cmd)
        salida = {"Parameters": [{"Name": "/eslabon/lab/alpaca/key_id", "Value": "KID"},
                                 {"Name": "/eslabon/lab/alpaca/secret", "Value": "SEC"}]}
        return types.SimpleNamespace(returncode=0, stdout=json.dumps(salida), stderr="")

    s = cl.credenciales_alpaca({}, cliente_ssm=cl.SsmCli(ejecutar=ejecutar))
    assert s == {"key_id": "KID", "secret": "SEC"} and "KID" not in repr(s)
    cmd = llamadas[0]
    assert cmd[:6] == ["aws", "--profile", "default", "--region", "us-east-1", "ssm"] and "--with-decryption" in cmd

    def falla(cmd, **kw):
        return types.SimpleNamespace(returncode=255, stdout="", stderr="detalle con VALOR")

    with pytest.raises(SinCredenciales) as e:
        cl.credenciales_alpaca({}, cliente_ssm=cl.SsmCli(ejecutar=falla))
    assert "VALOR" not in str(e.value)
