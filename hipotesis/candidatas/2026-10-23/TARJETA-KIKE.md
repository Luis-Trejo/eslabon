# Tarjeta para Kike — ronda 1 de la mesa (2026-10-23)

Datos propios al 2026-10-21 (`data/mesa/paquetes/2026-10-21-semanal.md`). Tres analistas, cuatro modelos, un escéptico.

## Lo que salió

| Tarjeta | Quién | Idea | Escéptico (Fable) |
|---|---|---|---|
| semis-claude-1 | Sonnet | Si TSMC sostiene ventas mensuales y aun así SOXX cae contra SPY, SOXX rebota relativo en 21 días | **Reformular**: hoy es "comprar caídas en el boom"; falta medir *sorpresa*, no tendencia |
| semis-claude-2 | Sonnet | Memoria/foundry anticipan a equipo con 1-4 semanas de rezago | **Descartar**: el cuant ya lo probó (~114 pruebas, nada); idea publicada (Cohen-Frazzini 2008) que se debilitó |
| macro-diario-1 | GPT-6 Astra | Dólar arriba + bonos largos abajo → equipo/red/enfriamiento pierden contra XLU | **Descartar**: regla hecha a la medida de octubre (n=1); XLU trae CEG y VST (la misma tesis de IA) |
| — | Sonnet (cuant) | 0 tarjetas: sin propagación con rezago entre eslabones en 2016-2026 | Resultado nulo útil: cuenta como 1 familia probada |

## La única candidata (si la quieres)

**Ventas mensuales de Taiwán como sorpresa, no como tendencia.** Reformulada por el escéptico:
- Señal: el dato mensual de TSMC **contra su guía trimestral** (sorpresa), fechado el día real del comunicado.
- Una sola prueba principal: SOXX menos SPY a 21 días después del comunicado, con reversión simple como control y
  fechas falsas (placebo) para ver si es casualidad.
- Por qué vale: usa nuestro archivo de Taiwán (fuente primaria que casi nadie archiva) y es barata de probar.
- Riesgo: ~130 meses de historia; el dato es público y seguido.

## Tu decisión (elige una)

1. **Sí:** paso la candidata reformulada a pre-registro (`docs/hipotesis/pre-registros/`) y entra a la rueda.
2. **No esta semana:** se archiva y la mesa sigue observando.

## Lo que aprendió la mesa en esta ronda

- Astra detectó un error en el paquete del coordinador (mediana mal calculada en capas pares): ya corregido.
- El salto de VRT del 2022-02-23 (-37 %) es real (resultados 4T21, 8-K en SEC), no un dato malo.
- Costo: 1 llamada a Astra `xhigh` (de 3 diarias) + 4 subagentes de Claude; ~15 minutos en total.
