"""t0 del pre-registro F01: primera sesión NYSE cuya apertura (9:30 ET) es posterior a la publicación.

La hora de publicación llega como datetime con zona (Taiwán es UTC+8 todo el año). La comparación se hace en
America/New_York, así que el cambio de horario de EE. UU. queda cubierto. Las sesiones vienen de un `Calendario`
(`eslabon.silver.calendario`: XNYS real o fijo para pruebas). Se asume apertura 9:30 ET en todas las sesiones
(NYSE tiene cierres anticipados, no aperturas tardías programadas).

Si solo se conoce la fecha (sin hora), `t0_solo_fecha` aplica una regla declarada:
- "conservadora": 23:59:59 hora de Taiwán (nunca adelanta t0; puede tirar el día del anuncio).
- "hora_tipica": la hora típica verificada que se pase (requiere evidencia; ver docs/hipotesis/F01-datos.md).
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from eslabon.silver.calendario import Calendario

TZ_TAIWAN = ZoneInfo("Asia/Taipei")
TZ_NY = ZoneInfo("America/New_York")
APERTURA = dt.time(9, 30)
FIN_DE_DIA_TW = dt.time(23, 59, 59)


def t0_desde_publicacion(publicado: dt.datetime, cal: Calendario, max_dias: int = 15) -> dt.date:
    if publicado.tzinfo is None:
        raise ValueError("la hora de publicación debe traer zona horaria")
    ny = publicado.astimezone(TZ_NY)
    dia = ny.date()
    sesiones = cal.sesiones(dia, dia + dt.timedelta(days=max_dias))
    for d in sorted(sesiones):
        apertura = dt.datetime.combine(d, APERTURA, tzinfo=TZ_NY)
        if apertura > ny:
            return d
    raise ValueError(f"sin sesión NYSE en {max_dias} días después de {publicado.isoformat()}")


def t0_solo_fecha(fecha_tw: dt.date, cal: Calendario, regla: str = "conservadora",
                  hora_tipica: dt.time | None = None) -> dt.date:
    if regla == "conservadora":
        hora = FIN_DE_DIA_TW
    elif regla == "hora_tipica":
        if hora_tipica is None:
            raise ValueError("regla 'hora_tipica' sin hora verificada")
        hora = hora_tipica
    else:
        raise ValueError(f"regla desconocida: {regla}")
    return t0_desde_publicacion(dt.datetime.combine(fecha_tw, hora, tzinfo=TZ_TAIWAN), cal)
