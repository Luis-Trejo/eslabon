"""Tarjeta de hipótesis: formato fijo de `docs/EQUIPO-ANALISTAS.md` §4.

El mismo esquema sirve para `codex exec --output-schema` (salidas estructuradas de OpenAI: todo objeto con
`additionalProperties: false` y todas sus propiedades en `required`) y para validar lo que regrese cualquier
proveedor antes de guardarlo.
"""

from __future__ import annotations

import json
from pathlib import Path

MAX_TARJETAS = 2  # por analista y por corrida (EQUIPO-ANALISTAS §5: 0-2 tarjetas diarias)

_EVIDENCIA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["afirmacion", "fuente", "fecha", "tipo"],
    "properties": {
        "afirmacion": {"type": "string"},
        "fuente": {"type": "string", "description": "URL o nombre del dato propio; vacío si no hay"},
        "fecha": {"type": "string", "description": "AAAA-MM-DD de la fuente; vacío si no hay"},
        "tipo": {"type": "string", "enum": ["EVIDENCIA", "DATO_PROPIO", "NO_VERIFICADO"]},
    },
}

_TARJETA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "hipotesis", "mecanismo", "evidencia", "universo", "horizonte", "como_probar",
        "que_la_descarta", "costos_esperados", "relacion", "confianza",
    ],
    "properties": {
        "hipotesis": {"type": "string", "description": "Una frase refutable"},
        "mecanismo": {"type": "string", "description": "Por qué económico, no solo correlación"},
        "evidencia": {"type": "array", "items": _EVIDENCIA},
        "universo": {"type": "string"},
        "horizonte": {"type": "string"},
        "como_probar": {"type": "string", "description": "Datos, métrica y prueba fuera de muestra"},
        "que_la_descarta": {"type": "string"},
        "costos_esperados": {"type": "string"},
        "relacion": {"type": "string", "description": "Hipótesis o lecciones existentes relacionadas"},
        "confianza": {"type": "string", "enum": ["baja", "media", "alta"]},
    },
}

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["tarjetas", "notas"],
    "properties": {
        "tarjetas": {"type": "array", "maxItems": MAX_TARJETAS, "items": _TARJETA},
        "notas": {"type": "string", "description": "Lo que el analista no pudo verificar o necesita"},
    },
}


class TarjetaInvalida(ValueError):
    """La respuesta del modelo no cumple el formato fijo."""


def _validar_objeto(valor, esquema: dict, ruta: str) -> None:
    tipo = esquema["type"]
    if tipo == "string":
        if not isinstance(valor, str):
            raise TarjetaInvalida(f"{ruta}: se esperaba texto")
        if "enum" in esquema and valor not in esquema["enum"]:
            raise TarjetaInvalida(f"{ruta}: '{valor}' no está en {esquema['enum']}")
    elif tipo == "array":
        if not isinstance(valor, list):
            raise TarjetaInvalida(f"{ruta}: se esperaba lista")
        if len(valor) > esquema.get("maxItems", len(valor)):
            raise TarjetaInvalida(f"{ruta}: más de {esquema['maxItems']} elementos")
        for i, v in enumerate(valor):
            _validar_objeto(v, esquema["items"], f"{ruta}[{i}]")
    elif tipo == "object":
        if not isinstance(valor, dict):
            raise TarjetaInvalida(f"{ruta}: se esperaba objeto")
        faltan = [k for k in esquema["required"] if k not in valor]
        sobran = [k for k in valor if k not in esquema["properties"]]
        if faltan or sobran:
            raise TarjetaInvalida(f"{ruta}: faltan {faltan}, sobran {sobran}")
        for k, sub in esquema["properties"].items():
            _validar_objeto(valor[k], sub, f"{ruta}.{k}")


def validar(respuesta: dict) -> dict:
    """Valida la respuesta completa ({tarjetas, notas}); la regresa tal cual si cumple."""
    _validar_objeto(respuesta, ESQUEMA, "respuesta")
    return respuesta


def escribir_esquema(ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(ESQUEMA, ensure_ascii=False, indent=2), encoding="utf-8")
    return ruta
