"""El descargador respeta robots.txt, usa caché, pausa y se detiene ante bloqueos (sin red)."""

import pytest

from eslabon.experimentos.f01.descarga import Bloqueado, Descargador, RespuestaHTTP

RETO = b"<html><title>Attention Required! | Cloudflare</title></html>"


def _d(tmp_path, respuestas, pausas):
    llamadas = []

    def get(url, ua):
        llamadas.append((url, ua))
        return respuestas[url]

    return Descargador(tmp_path, get=get, dormir=pausas.append, pausa_s=0.5), llamadas


def test_bloqueo_en_robots_detiene(tmp_path):
    d, llamadas = _d(tmp_path, {"https://x.com/robots.txt": RespuestaHTTP(403, RETO)}, [])
    with pytest.raises(Bloqueado):
        d.bajar("https://x.com/a")
    assert [u for u, _ in llamadas] == ["https://x.com/robots.txt"]  # no intenta la página
    assert "bloqueo" in (tmp_path / "manifiesto.jsonl").read_text(encoding="utf-8")


def test_robots_prohibe(tmp_path):
    r = {"https://x.com/robots.txt": RespuestaHTTP(200, b"User-agent: *\nDisallow: /privado")}
    d, llamadas = _d(tmp_path, r, [])
    with pytest.raises(Bloqueado):
        d.bajar("https://x.com/privado/1")
    assert len(llamadas) == 1


def test_cache_ua_y_pausa_minima(tmp_path):
    r = {"https://x.com/robots.txt": RespuestaHTTP(404, b""), "https://x.com/n/1": RespuestaHTTP(200, b"hola")}
    pausas = []
    d, llamadas = _d(tmp_path, r, pausas)
    assert d.pausa_s >= 2.0  # nunca menos de 2 s aunque se pida 0.5
    assert d.bajar("https://x.com/n/1") == b"hola"
    assert d.bajar("https://x.com/n/1") == b"hola"  # segunda vez desde caché
    assert len(llamadas) == 2 and all("radar-mercados" in ua for _, ua in llamadas)
    assert pausas and pausas[0] > 1.5


def test_reto_con_200_cuenta_como_bloqueo(tmp_path):
    r = {"https://x.com/robots.txt": RespuestaHTTP(404, b""), "https://x.com/n/2": RespuestaHTTP(200, RETO)}
    d, _ = _d(tmp_path, r, [])
    with pytest.raises(Bloqueado):
        d.bajar("https://x.com/n/2")
