"""Los User-Agent van solo en ASCII: un acento hizo que Cloudflare de Tiingo respondiera 403 (L-027, 2026-10-26)."""

import json
from pathlib import Path

from eslabon.conectores.comun import http
from eslabon.conectores.taiwan import archivador

RAIZ = Path(__file__).resolve().parents[1]


def test_user_agents_solo_ascii():
    sec = json.loads((RAIZ / "config" / "sec.json").read_text(encoding="utf-8"))["user_agent"]
    for ua in (http.VERSION_UA, archivador.USER_AGENT, sec):
        assert ua.isascii(), ua
