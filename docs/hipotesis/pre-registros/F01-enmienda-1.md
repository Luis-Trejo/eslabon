# F01 — Enmienda 1: fuente de comunicados y guías (2026-10-23)

> Aprobada por Kike el 2026-10-23 (D-026). **Nadie ha visto resultados** (ningún precio ni rendimiento se ha
> consultado para F01). Solo cambia la fuente de datos; el método, las variables, las muestras, la prueba primaria,
> las sensibilidades y los criterios de `F01-tsmc-sorpresa-mensual.md` quedan **idénticos**. Por eso no cuenta como
> intento adicional (decisión de Kike).

## Motivo

`pr.tsmc.com` e `investor.tsmc.com` bloquearon (403 de Cloudflare) la IP de la casa de Kike el 2026-10-23, incluso
desde su navegador. No se evade el bloqueo (ni cambio de IP ni RPA): regla dura 6.

## Cambios

1. **Comunicados mensuales y guías trimestrales:** se toman de los formularios **6-K** que TSMC (CIK 1046179) entrega
   a la SEC, vía EDGAR, con el User-Agent de `config/sec.json`.
2. **Hora de publicación:** se usa la **hora de recepción en EDGAR** (`acceptanceDateTime`, hora del Este). Es igual o
   posterior a la publicación en Taiwán, así que es conservadora: nunca adelanta información. `t0` = primera sesión
   NYSE cuya apertura es posterior a esa hora.
3. **Verificación de la serie (§2):** la serie histórica de nuestro archivo se compara contra los montos de los 6-K
   mensuales (las "69 filas `comunicado_mensual`" citadas en el pre-registro resultaron ser de Delta, no de TSMC).
4. Si algún mes o trimestre no tiene 6-K, se excluye y se reporta (como ya preveía el pre-registro).
