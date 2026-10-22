# PROGRESS — radar-mercados

## Done
- 2026-10-21 · Alta del repo: README y .gitignore (secretos, datos y artefactos fuera de git).
- 2026-10-21 · `docs/VISION.md`: qué buscamos, qué no, premisas y reglas duras.
- 2026-10-21 · Investigación de fase 0 en 7 notas crudas con fuentes fechadas (`docs/investigacion/01..07`): brokers
  EE.UU., Corea/HK/China, fuentes de datos, estado del arte y librerías, impuestos y regulación MX, infraestructura y
  costos, capa de conocimiento y redes.
- 2026-10-21 · `docs/INVESTIGACION-MERCADOS.md`: consolidado con respuestas cortas, costos con capital chico y
  pendientes para Kike.
- 2026-10-21 · `docs/CONOCIMIENTO.md` (agregado de Kike): fuentes, costo, términos, valor esperado, prioridad y diseño
  point-in-time; patrones heredados de la radiografía de praxia-marketing (solo lectura).
- 2026-10-21 · `docs/ARQUITECTURA.md`: lakehouse local DuckDB + Parquet (bronze/silver/gold), laboratorio con
  validación honesta, gestor de riesgo, candado de dinero real, observabilidad/HUD, libro fiscal.
- 2026-10-21 · `docs/PLAN.md`: fases 0-5 con criterios de salida medibles.

- 2026-10-21 · Ronda 2 tras las preguntas de Kike: `docs/FUENTES-Y-HORIZONTES.md` (evidencia verificada de fuentes,
  lecciones de Quantopian/AIEQ/Numerai y arquitecturas de referencia, margen por horizonte con datos reales). Notas
  `investigacion/08` y `09`; estudio reproducible en `research/horizontes/` (`.venv` local, datos fuera de git).
  Corregidas en `CONOCIMIENTO.md` las cifras que venían de memoria.

- 2026-10-21 · Archivador diario **provisional** de ingresos mensuales de Taiwán (`scripts/archivar/`, solo
  biblioteca estándar, con pruebas): TWSE `t187ap05_L` (listadas) y `_P` (no listadas), TPEx `mopsfin_t187ap05_O`
  (OTC) y `t187ap05_R` (emergentes). Guarda crudo en `data/archivo/taiwan/` + `manifiesto.jsonl`. Tarea de usuario
  `\radar-mercados\archivar-taiwan` a las 08:00 y 20:00 (CDMX). Corregido en `investigacion/10`: las listadas están
  en `_L`, no en `_P`.

- 2026-10-22 · **Historia IR de 15 empresas de la cadena de IA** (backfill opción b): descarga educada desde los
  sitios IR oficiales (robots + términos revisados por sitio, 1 petición/7 s, manifiesto con sha256) y CSV
  consolidado `data/archivo/taiwan/ir/ingresos_mensuales_15.csv` (1,168 filas): TSMC 2006-04+, MediaTek 2008-01+,
  Wistron 2007-01+, Hon Hai 2012-01+, GUC 2017-01+, Delta 2021-01+, Inventec 2022-01+, Accton 2023-06+, todas hasta
  2026-09. Validado contra la OpenAPI (sep-2026, ago-2026, sep-2025): 24/24 coinciden. Manuales por Kike: UMC, ASE,
  Alchip, Quanta, Wiwynn, Gigabyte, AVC. Scripts `ir_*.py` solo biblioteca estándar, con pruebas; detalle en
  `scripts/archivar/README.md`.

## In progress
- Revisión de Kike de la fase 0 + ronda 2. Siguiente plática: **arquitectura y flujos** (local vs nube, cifrado,
  medallion o no, capa rápida para intradía acotado).

## Next
- Fase 1, paso 1: repo base (`pyproject.toml`, `.venv`, ruff, pytest, pre-commit con detect-secrets, `config.py`).
- Fase 1, paso 2: spike de DuckLake → decisión escrita.
- Fase 1, paso 3: conectores Tiingo/Alpaca + security master + calendario (necesita llaves gratuitas de Kike).

## Notes
- Sin cuentas reales, sin credenciales, sin instalaciones globales en fase 0. Nada se descargó ni ejecutó de terceros.
- **Pendientes de Kike** (detalle en `docs/INVESTIGACION-MERCADOS.md` §9): confirmar si Alpaca acepta México; decidir
  si abrir/fondear IBKR; OK para datos de pago (~49 USD/mes) en fase 2; llevar 12 preguntas al contador; crear llaves
  gratuitas (Tiingo, Banxico SIE, OpenFIGI, Telegram) como variables `RADAR_*`; instalar `uv` si lo quiere; pedir acceso
  a Reddit Data API en fase 2.
- Varias cifras de IBKR salen de extractos oficiales porque su sitio bloqueó la descarga automática: revalidar a mano
  antes de abrir cuenta. Las cifras de papers citadas de memoria están marcadas [NV].
- DuckDB 2.0.0 salió el 2026-10-21: se fija 1.5.x hasta 1-2 parches.
- Cambio de mercado a vigilar: EE.UU. pasa a 23/5 desde el 6-dic-2026 (sujeto a los SIP).
- **Archivo de Taiwán (pendientes de Kike, detalle en `scripts/archivar/README.md`)**: (1) `data/` no tiene respaldo
  y solo vive en esta PC: decidir copia fuera de la PC; (2) backfill: no hay vía oficial permitida para scripts
  (OpenAPI solo trae el mes vigente; `mopsov` prohíbe robots y los términos de TWSE/TPEx prohíben descarga
  automatizada fuera de la OpenAPI). Opciones: pedir permiso a TWSE/TPEx, IR por empresa, agregador de terceros o
  quedarse con historia desde 2026-10-21 (*avance 2026-10-22: IR hecho para 8 de 15; faltan 7 manuales y decidir
  si usar 6-K de EDGAR para UMC/ASE, que pide un correo de contacto en el User-Agent*); (3) la tarea solo corre con sesión iniciada (StartWhenAvailable recupera
  corridas perdidas); (4) migrar a bronze y retirar el script cuando se decida la arquitectura.
