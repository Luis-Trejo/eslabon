"""Tres pruebas cortas del feed en vivo gratis (docs/investigacion/20, D-033). SOLO LECTURA de datos de mercado.

(a) `wss://stream.data.alpaca.markets/v2/test`: conectar, autenticar, suscribir FAKEPACA y recibir mensajes.
(b) `v2/iex`: suscribir 31 símbolos y confirmar el error 405 (symbol limit exceeded).
(c) Snapshot REST `feed=iex` de 5 símbolos: ¿trae precio y hora del último trade?

Las llaves salen de `eslabon.vivo.credenciales_locales` (entorno o SSM con el perfil default) y nunca se imprimen:
el mensaje de autenticación no se registra y de las respuestas solo se muestran campos de mercado.
Abre UNA conexión a la vez (el plan Basic permite 1) y la cierra antes de la siguiente.

Uso:  .venv\\Scripts\\python.exe scripts\\vivo\\pruebas_alpaca.py [--solo a|b|c] [--segundos 20]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

import requests  # noqa: E402
from websockets.asyncio.client import connect  # noqa: E402

from eslabon.vivo.credenciales_locales import credenciales_alpaca  # noqa: E402

CONFIG = json.loads((RAIZ / "config" / "vivo.json").read_text(encoding="utf-8"))


def _resumen_msg(m: dict) -> dict:
    """Solo campos de mercado/control (las respuestas de Alpaca no traen llaves, pero se filtra igual)."""
    return {k: v for k, v in m.items() if k in ("T", "S", "msg", "code", "p", "s", "t", "o", "h", "l", "c", "v", "x",
                                                "trades", "quotes", "bars", "updatedBars", "dailyBars", "statuses")}


async def _abrir(url: str, cred) -> tuple[object, list[dict]]:
    ws = await connect(url, open_timeout=15, close_timeout=5, max_size=2**20)
    vistos = json.loads(await asyncio.wait_for(ws.recv(), 10))
    await ws.send(json.dumps({"action": "auth", "key": cred["key_id"], "secret": cred["secret"]}))
    vistos += json.loads(await asyncio.wait_for(ws.recv(), 10))
    return ws, vistos


async def prueba_a(cred, segundos: float) -> dict:
    ws, control = await _abrir(CONFIG["url_stream_prueba"], cred)
    s = CONFIG["simbolo_prueba"]
    try:
        await ws.send(json.dumps({"action": "subscribe", "trades": [s], "quotes": [s], "bars": [s]}))
        tipos, ejemplos, fin = Counter(), {}, time.monotonic() + segundos
        while time.monotonic() < fin:
            try:
                lote = json.loads(await asyncio.wait_for(ws.recv(), max(0.1, fin - time.monotonic())))
            except asyncio.TimeoutError:
                break
            for m in lote:
                tipos[m.get("T")] += 1
                ejemplos.setdefault(m.get("T"), _resumen_msg(m))
    finally:
        await ws.close()
    return {"control": [_resumen_msg(m) for m in control], "tipos": dict(tipos), "ejemplos": ejemplos,
            "segundos": segundos}


async def prueba_b(cred) -> dict:
    ws, control = await _abrir(CONFIG["url_stream"], cred)
    extra = "DIA"  # del universo, fuera de la lista de 30
    simbolos = CONFIG["stream"] + [extra]
    respuestas = []
    try:
        await ws.send(json.dumps({"action": "subscribe", "trades": simbolos}))
        fin = time.monotonic() + 8
        while time.monotonic() < fin:
            try:
                lote = json.loads(await asyncio.wait_for(ws.recv(), max(0.1, fin - time.monotonic())))
            except asyncio.TimeoutError:
                break
            respuestas += [m for m in lote if m.get("T") in ("error", "subscription", "success")]
            if any(m.get("T") in ("error", "subscription") for m in lote):
                break
        # Control: con 30 (sin el extra) debe aceptar.
        await ws.send(json.dumps({"action": "subscribe", "trades": CONFIG["stream"]}))
        fin = time.monotonic() + 8
        while time.monotonic() < fin:
            try:
                lote = json.loads(await asyncio.wait_for(ws.recv(), max(0.1, fin - time.monotonic())))
            except asyncio.TimeoutError:
                break
            control_30 = [m for m in lote if m.get("T") in ("error", "subscription")]
            if control_30:
                respuestas += [{"control_30": True, **m} for m in control_30]
                break
    finally:
        await ws.close()
    salida = []
    for m in respuestas:
        r = _resumen_msg(m)
        if "trades" in r:
            r["trades"] = f"{len(r['trades'])} simbolos"
        if m.get("control_30"):
            r["control_30"] = True
        salida.append(r)
    return {"control": [_resumen_msg(m) for m in control], "pedidos": len(simbolos), "respuestas": salida}


def prueba_c(cred) -> dict:
    simbolos = ["SPY", "NVDA", "TSM", "SKHY", "DTCR"]
    r = requests.get(CONFIG["url_snapshots"], params={"symbols": ",".join(simbolos), "feed": "iex"},
                     headers={"APCA-API-KEY-ID": cred["key_id"], "APCA-API-SECRET-KEY": cred["secret"]}, timeout=20)
    salida = {"http": r.status_code, "simbolos": {}}
    if r.status_code != 200:
        salida["cuerpo"] = r.text[:300]
        return salida
    datos = r.json()
    for s in simbolos:
        x = datos.get(s) or {}
        lt, db, pdb = x.get("latestTrade") or {}, x.get("dailyBar") or {}, x.get("prevDailyBar") or {}
        salida["simbolos"][s] = {"ultimo_trade": {"p": lt.get("p"), "t": lt.get("t"), "x": lt.get("x")},
                                 "dailyBar": {k: db.get(k) for k in ("t", "o", "h", "l", "c", "v")},
                                 "prevDailyBar": {k: pdb.get(k) for k in ("t", "c")}}
    return salida


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--solo", choices=["a", "b", "c"])
    ap.add_argument("--segundos", type=float, default=20)
    args = ap.parse_args(argv)
    cred = credenciales_alpaca()
    print(f"Credenciales: {cred!r} (valores ocultos)")
    res = {}
    if args.solo in (None, "a"):
        res["a_test_fakepaca"] = asyncio.run(prueba_a(cred, args.segundos))
    if args.solo in (None, "b"):
        res["b_iex_31_simbolos"] = asyncio.run(prueba_b(cred))
    if args.solo in (None, "c"):
        res["c_snapshot_rest_iex"] = prueba_c(cred)
    print(json.dumps(res, ensure_ascii=True, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
