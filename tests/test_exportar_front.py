"""Exportador del front (scripts/front/exportar.py) con un Athena falso: forma de los JSON, ajuste por split,
salto de barras dudosas, splits futuros ignorados y cuadres."""

import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("exportar_front", RAIZ / "scripts" / "front" / "exportar.py")
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)

HOY = date(2026, 3, 2)
SESIONES = [HOY - timedelta(days=d) for d in range(90, 0, -1) if (HOY - timedelta(days=d)).weekday() < 5]
CORTE = SESIONES[-1]
EX_NVDA = SESIONES[30]  # split 10 por 1 de NVDA
DUDOSA_MU = SESIONES[40]  # barra imposible de MU en alpaca
DUDOSA_SPY_TIINGO = SESIONES[45]  # dudosa solo en tiingo: la barra de alpaca SÍ se usa


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "docs").mkdir()
    universo = {"grupos": {"etf_referencia": [{"ticker": "SPY", "rol": "mercado"}, {"ticker": "SMH", "rol": "semis"}],
                           "nucleo_p0": [{"ticker": "NVDA", "capa": "L02_diseno"}, {"ticker": "MU", "capa": "L03_memoria"}]}}
    (tmp_path / "config" / "universo_etapa1.json").write_text(json.dumps(universo), encoding="utf-8")
    (tmp_path / "config" / "liberacion_historia.json").write_text(json.dumps({"liberado_desde": {"SPY": "2000-01-03"}}),
                                                                  encoding="utf-8")
    (tmp_path / "docs" / "universo-ia-v0.csv").write_text(
        "capa,ticker,nombre,tamano,liquidez_aprox_usd_dia,sic_mx,prioridad,nota\n"
        "L02_diseno,NVDA,NVIDIA,mega,>1000M,Si,P0,lider\nETF,SPY,SPDR S&P 500,ETF,>1000M,Si,P0,benchmark\n",
        encoding="utf-8")
    return tmp_path


def barras(fuente):
    filas = []
    for i, d in enumerate(SESIONES):
        for t, base in (("SPY", 500.0), ("SMH", 250.0), ("NVDA", 1000.0), ("MU", 100.0)):
            c = base * (1 + 0.001 * i)
            if t == "NVDA" and d >= EX_NVDA:
                c /= 10  # el crudo cae 10x en la fecha ex
            if t == "MU" and d == DUDOSA_MU and fuente == "alpaca":
                c = 1.0  # precio imposible
            filas.append({"fuente": fuente, "ticker": t, "fecha": d.isoformat(), "apertura": c, "maximo": c * 1.01,
                          "minimo": c * 0.99, "cierre": c, "volumen": 1_000_000})
    return filas


class AthenaFalso:
    def __init__(self, split_nvda=10.0, tiingo_desfase=None):
        self.sql = []
        self.split_nvda = split_nvda
        self.tiingo_desfase = tiingo_desfase or {}

    def __call__(self, sql):
        self.sql.append(sql)
        assert sql.lstrip().upper().startswith("SELECT")
        if "barras_dudosas" in sql:
            return [{"fuente": "alpaca", "ticker": "MU", "fecha": DUDOSA_MU.isoformat(), "id_correccion": "C-T1"},
                    {"fuente": "tiingo", "ticker": "SPY", "fecha": DUDOSA_SPY_TIINGO.isoformat(), "id_correccion": "C-T2"}]
        if "acciones_corporativas" in sql:
            return [{"fuente": "alpaca", "ticker": "NVDA", "fecha_ex": EX_NVDA.isoformat(), "factor_split": self.split_nvda},
                    {"fuente": "tiingo", "ticker": "NVDA", "fecha_ex": EX_NVDA.isoformat(), "factor_split": self.split_nvda},
                    {"fuente": "alpaca", "ticker": "MU", "fecha_ex": (HOY + timedelta(days=20)).isoformat(), "factor_split": 3.0}]
        if "macro_diaria" in sql:
            return [{"serie": "DGS10", "fecha": "2026-02-26", "valor": "4.1"}, {"serie": "DGS10", "fecha": "2026-02-27", "valor": "4.2"},
                    {"serie": "VIXCLS", "fecha": "2026-02-27", "valor": "18.5"}]
        if "barras_diarias" in sql and "apertura" not in sql:  # cierres de tiingo en la última sesión
            return [{"ticker": f["ticker"], "fecha": f["fecha"], "cierre": f["cierre"] * (1 + self.tiingo_desfase.get(f["ticker"], 0))}
                    for f in barras("tiingo") if f["fecha"] == CORTE.isoformat()]
        if "barras_diarias" in sql:
            return barras("alpaca") if "'alpaca'" in sql else []
        raise AssertionError(f"consulta inesperada: {sql}")


def test_forma_de_los_json(raiz):
    archivos, meta = ex.construir(AthenaFalso(), HOY, anios=1, raiz=raiz)
    assert set(archivos) == {"universo.json", "capas.json", "macro.json"} | {f"velas/{t}.json" for t in ("SPY", "SMH", "NVDA", "MU")}
    u = archivos["universo.json"]
    assert u["meta"]["simulado"] is False and u["unidadPrecio"] == "usd" and u["sesion"] == CORTE.isoformat()
    campos = {"ticker", "nombre", "capa", "anillo", "prioridad", "sicMx", "liquidez", "nota", "precio", "variacionPct",
              "rol", "etfReferencia", "variaciones", "ultimaSesion"}
    for i in u["instrumentos"]:
        assert set(i) == campos
    por = {i["ticker"]: i for i in u["instrumentos"]}
    assert por["SPY"]["anillo"] == "contexto" and por["SPY"]["capa"] == "ETF" and por["SPY"]["rol"] == "control"
    assert por["NVDA"]["anillo"] == "nucleo" and por["NVDA"]["nombre"] == "NVIDIA" and por["NVDA"]["etfReferencia"] == "SMH"
    assert por["MU"]["etfReferencia"] == "SMH" and set(por["MU"]["variaciones"]) == {"1d", "1s", "1m", "3m", "12m"}
    v = archivos["velas/NVDA.json"]
    assert v["unidad"] == "usd" and v["meta"]["simulado"] is False
    assert set(v["velas"][0]) == {"t", "o", "h", "l", "c", "v"}
    c = archivos["capas.json"]
    assert len(c["fechas"]) == len(SESIONES)
    assert {x["id"] for x in c["capas"]} == {"L02_diseno", "L03_memoria"}  # sin ETFs
    for x in c["capas"]:
        assert len(x["serie"]) == len(c["fechas"]) and x["serie"][0] == 100
    m = {s["id"]: s for s in archivos["macro.json"]["series"]}
    assert m["DGS10"]["valor"] == 4.2 and m["DGS10"]["previo"] == 4.1 and m["DGS2"]["valor"] is None
    assert meta["fechaCorte"] == CORTE.isoformat() and meta["tipo"] == "cierre_diario"


def test_ajuste_por_split_y_splits_futuros(raiz):
    archivos, meta = ex.construir(AthenaFalso(), HOY, anios=1, raiz=raiz)
    velas = {v["t"]: v for v in archivos["velas/NVDA.json"]["velas"]}
    antes = SESIONES[29].isoformat()
    # crudo antes de la ex: 1000*(1+0.029) → ajustado /10; volumen ×10
    assert velas[antes]["c"] == pytest.approx(1000 * 1.029 / 10, abs=1e-3)
    assert velas[antes]["v"] == 10_000_000
    r = velas[EX_NVDA.isoformat()]["c"] / velas[antes]["c"] - 1
    assert abs(r) < 0.01
    assert meta["cuadres"]["splits"]["estado"] == "ok" and len(meta["cuadres"]["splits"]["enVentana"]) == 1
    # el split futuro de MU (después del corte) no se aplica: el último precio de MU es el crudo
    assert any(s.startswith("MU ") for s in meta["cuadres"]["splits"]["futurosIgnorados"])
    mu = archivos["velas/MU.json"]["velas"]
    assert mu[-1]["c"] == pytest.approx(100 * (1 + 0.001 * (len(SESIONES) - 1)), abs=1e-3)


def test_salta_barras_dudosas_por_fuente(raiz):
    archivos, meta = ex.construir(AthenaFalso(), HOY, anios=1, raiz=raiz)
    fechas_mu = {v["t"] for v in archivos["velas/MU.json"]["velas"]}
    assert DUDOSA_MU.isoformat() not in fechas_mu
    assert all(v["c"] > 50 for v in archivos["velas/MU.json"]["velas"])
    # la dudosa de tiingo no quita la barra de alpaca del mismo día
    assert DUDOSA_SPY_TIINGO.isoformat() in {v["t"] for v in archivos["velas/SPY.json"]["velas"]}
    d = meta["cuadres"]["barrasDudosas"]
    assert d["enSilver"] == 2 and d["exportadas"] == [] and d["estado"] == "ok"
    assert d["saltadasEnVentana"] == [f"MU {DUDOSA_MU} (alpaca)"]


def test_cuadres_ok_y_aviso(raiz):
    _, meta = ex.construir(AthenaFalso(), HOY, anios=1, raiz=raiz)
    c = meta["cuadres"]
    assert c["estado"] == "ok"
    assert c["cruceFuentes"]["filas"] == 4 and c["cruceFuentes"]["coincidenPct"] == 100.0
    assert c["tickersUltimaSesion"] == {"esperados": 4, "conDato": 4, "faltan": [], "estado": "ok"}
    assert c["consistenciaUniverso"]["estado"] == "ok"

    _, meta = ex.construir(AthenaFalso(tiingo_desfase={"SPY": 0.01}), HOY, anios=1, raiz=raiz)
    x = meta["cuadres"]["cruceFuentes"]
    assert x["coincidenPct"] == 75.0 and x["difMaxTicker"] == "SPY" and x["difMaxPct"] == pytest.approx(0.990, abs=1e-3)
    assert x["estado"] == "aviso" and meta["cuadres"]["estado"] == "aviso"


def test_split_mal_registrado_es_falla_critica(raiz):
    _, meta = ex.construir(AthenaFalso(split_nvda=2.0), HOY, anios=1, raiz=raiz)
    assert meta["cuadres"]["splits"]["malAjustados"] and meta["cuadres"]["estado"] == "falla"


def test_solo_select_y_sin_tiingo_si_no_hace_falta(raiz):
    a = AthenaFalso()
    ex.construir(a, HOY, anios=1, raiz=raiz)
    assert all(s.lstrip().startswith("SELECT") for s in a.sql)
    assert not any("'tiingo'" in s and "apertura" in s for s in a.sql)  # 1 año: solo alpaca para las velas
    with pytest.raises(ValueError):
        ex.Athena()("DROP TABLE x")


def test_publicar_escribe_meta_al_final_y_limpia(raiz, tmp_path):
    archivos, meta = ex.construir(AthenaFalso(), HOY, anios=1, raiz=raiz)
    destino = tmp_path / "datos"
    (destino / "velas").mkdir(parents=True)
    (destino / "velas" / "VIEJO.json").write_text("{}", encoding="utf-8")
    ex.publicar(archivos, meta, destino)
    assert not (destino / "velas" / "VIEJO.json").exists()
    assert json.loads((destino / "meta.json").read_text(encoding="utf-8"))["fechaCorte"] == CORTE.isoformat()
    u = json.loads((destino / "universo.json").read_text(encoding="utf-8"))
    assert len(u["instrumentos"]) == 4
    assert (destino / "universo.json").read_bytes()[:1] == b"{"  # sin BOM
    assert not (tmp_path / "datos.nuevo").exists()
    texto = ex.reporte(meta)
    assert "ESTADO: OK" in texto
    texto.encode("cp1252")  # imprimible en la consola de Windows


# ---------------------------------------------------------------- extremo_erroneo (C-007 NVDA 2024-06-10)

EXTREMO_SMH = SESIONES[50]


def _correccion_extremo(raiz, campo="maximo", estado="aprobada", ticker="SMH"):
    c = {"id": "C-T7", "ticker": ticker, "fecha": EXTREMO_SMH.isoformat(), "tipo": "extremo_erroneo", "campo": campo,
         "fuente_afectada": "alpaca", "motivo": "prueba", "autor": "pruebas", "registrado": "2026-10-24",
         "estado": estado, "evidencia": [{"url": "athena:x", "fecha": "2026-10-24"}]}
    (raiz / "config" / "correcciones_precios.json").write_text(json.dumps({"correcciones": [c]}), encoding="utf-8")


class AthenaExtremo(AthenaFalso):
    """SMH en alpaca trae un máximo imposible (+60 %) en EXTREMO_SMH; tiingo trae la barra buena (o no la trae)."""

    def __init__(self, tiingo_barra=True, tiingo_cierre_factor=1.0, dudosa_en_silver=False):
        super().__init__()
        self.tiingo_barra, self.factor, self.dudosa_en_silver = tiingo_barra, tiingo_cierre_factor, dudosa_en_silver

    def __call__(self, sql):
        filas = super().__call__(sql)
        if "barras_dudosas" in sql and self.dudosa_en_silver:
            return filas + [{"fuente": "alpaca", "ticker": "SMH", "fecha": EXTREMO_SMH.isoformat(), "id_correccion": "C-T7"}]
        if "barras_diarias" in sql and "apertura" in sql:
            if "'alpaca'" in sql:
                for f in filas:
                    if f["ticker"] == "SMH" and f["fecha"] == EXTREMO_SMH.isoformat():
                        f["maximo"] = f["cierre"] * 1.6
                        if self.minimo_malo:
                            f["minimo"] = f["cierre"] * 0.4
            elif "'tiingo'" in sql and self.tiingo_barra:
                assert "SMH" in sql and EXTREMO_SMH.isoformat() in sql
                filas = [dict(f, cierre=f["cierre"] * self.factor) for f in barras("tiingo")
                         if f["ticker"] == "SMH" and f["fecha"] == EXTREMO_SMH.isoformat()]
        return filas

    minimo_malo = False


def _vela(archivos, t, d):
    return next(v for v in archivos[f"velas/{t}.json"]["velas"] if v["t"] == d.isoformat())


def test_sin_correccion_la_mecha_imposible_se_ve(raiz):
    archivos, meta = ex.construir(AthenaExtremo(), HOY, anios=1, raiz=raiz)
    v = _vela(archivos, "SMH", EXTREMO_SMH)
    assert v["h"] == pytest.approx(v["c"] * 1.6, rel=1e-3)
    assert any(m.startswith(f"SMH {EXTREMO_SMH}") for m in meta["cuadres"]["mechasExtremas"])
    assert meta["correcciones"]["extremosAplicados"] == []


def test_extremo_erroneo_toma_el_maximo_de_la_otra_fuente(raiz):
    _correccion_extremo(raiz)
    a = AthenaExtremo(dudosa_en_silver=True)  # aunque silver ya la registre en barras_dudosas, la barra NO se salta
    archivos, meta = ex.construir(a, HOY, anios=1, raiz=raiz)
    v = _vela(archivos, "SMH", EXTREMO_SMH)
    assert v["h"] == pytest.approx(v["c"] * 1.01, rel=1e-6)  # el máximo de tiingo
    assert v["c"] == pytest.approx(250 * (1 + 0.001 * 50), abs=1e-3)  # el cierre (bueno) no cambia
    x = meta["correcciones"]["extremosAplicados"]
    assert len(x) == 1 and x[0]["id"] == "C-T7" and x[0]["metodo"] == "otra_fuente"
    assert x[0]["otraFuente"]["fuente"] == "tiingo" and x[0]["otraFuente"]["difCierrePct"] == 0
    assert x[0]["original"] == pytest.approx(v["c"] * 1.6, rel=1e-6)
    c = meta["cuadres"]
    assert c["extremosCorregidos"] == {"aplicados": 1, "otraFuente": 1, "recortados": 0, "siguenImposibles": [],
                                       "estado": "ok"}
    assert c["estado"] == "ok" and not any(m.startswith("SMH ") for m in c["mechasExtremas"])
    assert c["barrasDudosas"]["saltadasEnVentana"] == [f"MU {DUDOSA_MU} (alpaca)"]
    assert "C-T7" in archivos["velas/SMH.json"]["meta"]["nota"]
    assert sum(1 for s in a.sql if "'tiingo'" in s and "apertura" in s) == 1  # una sola consulta puntual
    ex.reporte(meta).encode("cp1252")


@pytest.mark.parametrize("kwargs, motivo", [
    ({"tiingo_barra": False}, "sin barra de tiingo"),
    ({"tiingo_cierre_factor": 1.02}, "no cuadra"),
])
def test_extremo_sin_otra_fuente_que_cuadre_se_recorta_al_cuerpo(raiz, kwargs, motivo):
    _correccion_extremo(raiz)
    archivos, meta = ex.construir(AthenaExtremo(**kwargs), HOY, anios=1, raiz=raiz)
    v = _vela(archivos, "SMH", EXTREMO_SMH)
    assert v["h"] == pytest.approx(max(v["o"], v["c"]))
    x = meta["correcciones"]["extremosAplicados"][0]
    assert x["metodo"] == "recorte_al_cuerpo" and motivo in x["motivo"]
    assert meta["cuadres"]["extremosCorregidos"]["estado"] == "aviso" and meta["cuadres"]["estado"] == "aviso"


def test_extremo_minimo_y_propuestas_no_se_aplican(raiz):
    _correccion_extremo(raiz, estado="propuesta")
    _, meta = ex.construir(AthenaExtremo(), HOY, anios=1, raiz=raiz)
    assert meta["correcciones"]["extremosAplicados"] == []
    _correccion_extremo(raiz, campo="minimo")
    a = AthenaExtremo()
    a.minimo_malo = True
    archivos, meta = ex.construir(a, HOY, anios=1, raiz=raiz)
    v = _vela(archivos, "SMH", EXTREMO_SMH)
    assert v["l"] == pytest.approx(v["c"] * 0.99, rel=1e-6)
    assert meta["correcciones"]["extremosAplicados"][0]["campo"] == "minimo"


def test_extremo_fuera_de_ventana_se_reporta(raiz):
    _correccion_extremo(raiz, ticker="QQQ")
    _, meta = ex.construir(AthenaExtremo(), HOY, anios=1, raiz=raiz)
    assert meta["correcciones"]["extremosNoAplicados"][0]["id"] == "C-T7"
    assert meta["cuadres"]["extremosCorregidos"]["aplicados"] == 0
