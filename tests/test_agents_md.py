"""AGENTS.md (Codex) es espejo de CLAUDE.md: mismas reglas para cualquier agente (Kike lo agregó el 2026-10-27)."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _cuerpo(nombre: str) -> list[str]:
    lineas = (RAIZ / nombre).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    return lineas[1:]  # la primera línea es el título, que cambia


def test_agents_md_igual_a_claude_md():
    assert _cuerpo("AGENTS.md") == _cuerpo("CLAUDE.md"), "Actualiza AGENTS.md copiando CLAUDE.md (solo cambia el título)"
