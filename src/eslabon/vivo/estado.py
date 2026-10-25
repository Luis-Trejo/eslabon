"""Estado en memoria del relay: último precio por símbolo, vela del día (IEX), contadores y cierre IEX de las 16:00.

Puro (sin red), para probarlo sin Alpaca. Las horas de mercado se calculan en ET (America/New_York, con horario de
verano vía `zoneinfo`).
"""

from __future__ import annotations

import datetime as dt
import time
from collections import deque
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
APERTURA_IEX = dt.time(8, 0)
APERTURA = dt.time(9, 30)
CIERRE = dt.time(16, 0)
CIERRE_IEX = dt.time(17, 0)


def parsear_t(t: str | None) -> dt.datetime | None:
    """RFC 3339 de Alpaca (hasta nanosegundos, con Z) → datetime UTC."""
    if not t:
        return None
    s = str(t).strip().replace("Z", "+00:00")
    if "." in s:
        cabeza, resto = s.split(".", 1)
        i = next((k for k, ch in enumerate(resto) if not ch.isdigit()), len(resto))
        s = f"{cabeza}.{resto[:i][:6].ljust(6, '0')}{resto[i:]}"
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def a_et(d: dt.datetime) -> dt.datetime:
    return d.astimezone(ET)


def en_regular(d_et: dt.datetime) -> bool:
    return APERTURA <= d_et.time() < CIERRE


def horario_iex(ahora_et: dt.datetime) -> bool:
    """IEX opera 8:00-17:00 ET de lunes a viernes (los feriados se detectan porque no hay operaciones del día)."""
    return ahora_et.weekday() < 5 and APERTURA_IEX <= ahora_et.time() < CIERRE_IEX


class Estado:
    def __init__(self, reloj=time.time, modo: str = "iex"):
        self.reloj = reloj
        self.modo = modo
        self.precios: dict[str, dict] = {}
        self.sucios: set[str] = set()
        self.cierre_1600: dict[str, dict] = {}
        self.dailybar: dict[str, dict] = {}
        self._marcas: deque[float] = deque()
        self.mensajes = 0
        self.ultimo_msg: float | None = None
        self.ultimo_snapshot: float | None = None
        self.errores: deque[dict] = deque(maxlen=8)
        self.reconexiones = 0
        self.conectado = False
        self.stream_activo = True
        self.simbolos_stream: list[str] = []
        self.simbolos_rest: list[str] = []
        self.descartados = 0
        self.clientes = 0

    # ------------------------------------------------------------ entradas
    def contar(self, n: int = 1) -> None:
        ahora = self.reloj()
        self.mensajes += n
        self.ultimo_msg = ahora
        for _ in range(n):
            self._marcas.append(ahora)
        while self._marcas and self._marcas[0] < ahora - 10:
            self._marcas.popleft()

    def error(self, codigo, msg: str) -> None:
        self.errores.append({"codigo": codigo, "msg": str(msg)[:200],
                             "hora": dt.datetime.fromtimestamp(self.reloj(), dt.timezone.utc).isoformat(timespec="seconds")})

    def _fila(self, s: str) -> dict:
        return self.precios.setdefault(s, {"p": None, "t": None, "dia": None, "o": None, "h": None, "l": None,
                                           "origen": None})

    def trade(self, s: str, p, t: str | None, origen: str = "ws") -> bool:
        d = parsear_t(t)
        if d is None or p is None or not float(p) > 0:
            return False
        p = float(p)
        f = self._fila(s)
        previa = parsear_t(f["t"])
        if previa is not None and d < previa:
            return False  # llegó tarde (p. ej. snapshot más viejo que el stream)
        d_et = a_et(d)
        dia = d_et.date().isoformat()
        if f["dia"] != dia:  # día nuevo: la vela del día empieza de cero
            f.update(o=None, h=None, l=None)
        f.update(p=p, t=d.isoformat().replace("+00:00", "Z"), dia=dia, origen=origen)
        if en_regular(d_et) or self.modo == "prueba":
            if f["o"] is None:
                f["o"] = p
            f["h"] = p if f["h"] is None else max(f["h"], p)
            f["l"] = p if f["l"] is None else min(f["l"], p)
        if d_et.time() <= CIERRE and self.modo != "prueba":
            c = self.cierre_1600.get(s)
            if c is None or c["dia"] != dia or parsear_t(c["t"]) <= d:
                self.cierre_1600[s] = {"p": p, "t": f["t"], "dia": dia, "origen": origen}
        self.sucios.add(s)
        return True

    def barra(self, s: str, b: dict) -> None:
        """Barra de minuto del stream: extiende máximo/mínimo del día si es de la sesión regular."""
        d = parsear_t(b.get("t"))
        if d is None:
            return
        d_et = a_et(d)
        f = self._fila(s)
        if f["dia"] == d_et.date().isoformat() and (en_regular(d_et) or self.modo == "prueba"):
            if b.get("h") is not None:
                f["h"] = max(f["h"] or b["h"], b["h"])
            if b.get("l") is not None:
                f["l"] = min(f["l"] or b["l"], b["l"])
            if f["o"] is None and b.get("o") is not None:
                f["o"] = b["o"]
            self.sucios.add(s)

    def snapshot(self, s: str, x: dict) -> None:
        """Snapshot REST: último trade y vela del día de IEX (dailyBar = sesión regular). Un trade más viejo que el
        del stream se ignora (`trade` compara horas)."""
        lt = x.get("latestTrade") or {}
        db = x.get("dailyBar") or {}
        if lt:
            self.trade(s, lt.get("p"), lt.get("t"), origen="rest")
        d = parsear_t(db.get("t"))
        if d is not None and db.get("c") is not None:
            dia = a_et(d + dt.timedelta(hours=6)).date().isoformat()  # dailyBar t = medianoche ET del día
            self.dailybar[s] = {"dia": dia, "c": db.get("c"), "o": db.get("o"), "h": db.get("h"), "l": db.get("l")}
            f = self._fila(s)
            if f["dia"] == dia:
                f["o"] = db.get("o") if db.get("o") is not None else f["o"]
                if db.get("h") is not None:
                    f["h"] = max(f["h"] or db["h"], db["h"])
                if db.get("l") is not None:
                    f["l"] = min(f["l"] or db["l"], db["l"])
                self.sucios.add(s)

    # ------------------------------------------------------------ salidas
    def mercado_abierto(self) -> bool:
        if self.modo == "prueba":
            return self.ultimo_msg is not None
        ahora_et = dt.datetime.fromtimestamp(self.reloj(), ET)
        hoy = ahora_et.date().isoformat()
        return horario_iex(ahora_et) and any(f["dia"] == hoy for f in self.precios.values())

    def meta(self) -> dict:
        ahora = self.reloj()
        while self._marcas and self._marcas[0] < ahora - 10:
            self._marcas.popleft()
        iso = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).isoformat(timespec="seconds") if x else None
        return {
            "modo": self.modo, "abierto": self.mercado_abierto(), "conectado": self.conectado,
            "streamActivo": self.stream_activo, "mensajesPorSeg": round(len(self._marcas) / 10, 2),
            "mensajes": self.mensajes, "ultimoMensaje": iso(self.ultimo_msg), "ultimoSnapshot": iso(self.ultimo_snapshot),
            "reconexiones": self.reconexiones, "errores": list(self.errores), "clientes": self.clientes,
            "simbolosStream": len(self.simbolos_stream), "simbolosRest": len(self.simbolos_rest),
            "descartados": self.descartados, "ahora": iso(ahora),
        }

    def tomar_lote(self) -> dict[str, dict]:
        salida = {s: dict(self.precios[s]) for s in sorted(self.sucios) if self.precios.get(s, {}).get("p") is not None}
        self.sucios.clear()
        return salida

    def todo(self) -> dict[str, dict]:
        return {s: dict(f) for s, f in sorted(self.precios.items()) if f.get("p") is not None}

    def registro_cierre(self) -> dict[str, dict]:
        """{dia: {ticker: {ultimo_1600, dailyBar_c}}} para el cuadre del día siguiente (data/vivo/)."""
        por_dia: dict[str, dict] = {}
        for s, c in self.cierre_1600.items():
            por_dia.setdefault(c["dia"], {}).setdefault(s, {})["ultimo_1600"] = c
        for s, b in self.dailybar.items():
            por_dia.setdefault(b["dia"], {}).setdefault(s, {})["dailyBar_c"] = b["c"]
        return por_dia
