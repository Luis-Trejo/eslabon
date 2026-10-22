# radar-mercados

Plataforma personal de datos y trading algorítmico multi-mercado (EE.UU. → Corea → Hong Kong/China):
historia bien arquitectada, backtesting honesto, paper trading y ejecución con riesgo controlado.

**Estado:** Fase 0 terminada el 2026-10-21 (investigación y arquitectura en papel), en espera de la revisión de Kike.
Sin cuentas reales, sin código de ejecución.

## Fuente de verdad

| Documento | Qué contiene |
|---|---|
| [docs/VISION.md](docs/VISION.md) | Qué buscamos, qué no, reglas duras |
| [docs/INVESTIGACION-MERCADOS.md](docs/INVESTIGACION-MERCADOS.md) | Brokers, mercados, datos, estado del arte, impuestos (con fuentes y fechas) |
| [docs/FUNCIONAL.md](docs/FUNCIONAL.md) | Diseño funcional: la rueda de iteración, escenarios A y B, modelo de conocimiento, orden de construcción |
| [docs/FUENTES-Y-HORIZONTES.md](docs/FUENTES-Y-HORIZONTES.md) | Evidencia verificada de fuentes, lecciones de quienes lo intentaron, margen por horizonte |
| [docs/CONOCIMIENTO.md](docs/CONOCIMIENTO.md) | Scraper y base de conocimiento: fuentes, costo, términos, valor esperado, prioridad |
| [docs/ARQUITECTURA-NUBE.md](docs/ARQUITECTURA-NUBE.md) | Arquitectura en nube: requisitos, medallion sí/no, 3 opciones con costos, ADRs (borrador para decisión) |
| [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) | Borrador v1 local-first (principios vigentes; el dónde lo reemplaza ARQUITECTURA-NUBE) |
| [docs/REVISION-INDEPENDIENTE.md](docs/REVISION-INDEPENDIENTE.md) | Red team con Fable: 26 hallazgos |
| [docs/investigacion/](docs/investigacion/) | Notas crudas de la fase 0 con todas las fuentes numeradas |
| [docs/PLAN.md](docs/PLAN.md) | Fases con criterios de salida medibles |
| [PROGRESS.md](PROGRESS.md) | Done / In progress / Next / Notes |

## Reglas duras (resumen)

1. Nada de dinero real ni órdenes reales sin el OK explícito de Kike en el momento.
2. Credenciales solo por variables de entorno; nunca en archivos, git ni logs.
3. El gestor de riesgo va antes que cualquier modelo; ninguna señal llega a ejecución sin pasar por él.
4. Backtesting honesto: fuera de muestra, walk-forward, costos reales, sin look-ahead ni sesgo de supervivencia.
5. Evidencia o nada: toda afirmación de rendimiento con su corrida, periodo y costos.
