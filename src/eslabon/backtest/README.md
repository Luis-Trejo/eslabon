# `eslabon.backtest` — backtest honesto de pesos diarios (rebanada 1)

Estrategia → gestor de riesgo → órdenes → ejecución en **t+1 (apertura)** con costos del broker y **capital real**.
Diseño: `docs/ARQUITECTURA.md` §5 y §8, `docs/FUNCIONAL.md` §4 y §7.

## Uso

```python
from eslabon.datos import FuenteSintetica, Panel          # luego: FuenteTiingo / FuenteAlpaca (rebanada 0)
from eslabon.backtest import (ConfigBacktest, ModeloCostos, correr_backtest, correr_benchmark,
                              generar_reporte, registrar_corrida, interruptor_burbuja, auditar_look_ahead)
from eslabon.estrategias import TrendMultiactivo, ConfigTrend
from eslabon.validacion import RegistroIntentos

panel = Panel.desde_fuente(fuente, simbolos, "2010-01-01", "2026-10-20")   # crudos + acciones corporativas
c1 = TrendMultiactivo(ConfigTrend(lookbacks_meses=(3, 6, 12), vol_objetivo=0.10))
cfg = ConfigBacktest(capital=540, costos=ModeloCostos.para("ibkr_tiered"), rebalanceo="mensual",
                     catalogo=catalogo, interruptores=interruptor_burbuja("SMH", "SPY"),
                     desde=panel.fechas[c1.config.historia_minima])
res = correr_backtest(c1, panel, cfg)            # equity neta, operaciones, decisiones del gestor, eventos
bench = correr_benchmark(panel, cfg, "SPY")      # buy & hold neto, mismo broker y capital, sin gestor
reg = RegistroIntentos("data/registro/intentos.jsonl")
rep = generar_reporte(res, bench, registro=reg, nombre="C1 IBKR 540")
print(rep.texto())                               # incluye linea_sharpe_minimo con el N del registro
registrar_corrida(reg, c1.familia, c1.config.como_dict() | {"broker": "ibkr_tiered", "capital": 540}, rep)
assert auditar_look_ahead(lambda p: c1, panel) == []
```

## Garantías

- **Paridad / sin look-ahead:** la estrategia recibe `panel.vista(t)`: solo filas `<= t`, con precios ajustados
  usando únicamente acciones corporativas `<= t`. Decide al cierre de `t`; el gestor convierte pesos en cantidades
  con el cierre de `t`; se ejecuta a la apertura de `t+1` (ventas primero; si la apertura subió y no alcanza el
  efectivo, la compra se recorta y queda en `eventos`). `auditar_look_ahead` atrapa estrategias que precalculan con
  toda la serie (compara panel completo vs truncado en `t`).
- **Gestor en cada rebalanceo:** `eslabon.riesgo.evaluar` con covarianza de 60 sesiones (sin ella rechaza aumentos),
  pérdidas diaria/drawdown/total (`topes_perdida=True`), H-IA5 opcional y frescura de datos. Sus decisiones quedan
  en `res.decisiones`; lo ejecutado nunca excede lo aprobado.
- **Contabilidad en precios crudos:** splits multiplican acciones, dividendos entran como efectivo neto de retención
  (EE.UU. 10 % con W-8BEN). Acciones enteras o fracción según `catalogo` **y** broker (IBKR por API: enteras).

## Costos (`ModeloCostos`)

| Concepto | Defecto | Fuente |
|---|---|---|
| IBKR Tiered / Fixed | 0.0035 USD/acc. mín. 0.35 / 0.005 mín. 1; máx. 1 % | investigacion/01 |
| Alpaca | 0, fracciones | investigacion/01 |
| SEC (ventas) / TAF | 20.60 USD por millón, al centavo hacia arriba / 0 en 2026 | FUENTES-Y-HORIZONTES §4 |
| Corea / Hong Kong | 0.20 % venta / 0.1 % por lado; IBKR 0.06 % y 0.08 % con mínimos | investigacion/02 |
| Spread | mediana del emisor por instrumento; 5 pb si falta; `multiplicador_spread` | FUENTES-Y-HORIZONTES §4 |
| Deslizamiento | 1 pb + 2 % de la vol diaria | **supuesto** |
| FX de fondeo | 0.5 % al entrar (y al salir en `equity_final_con_salida_fx`) | **supuesto** |

## Pendiente

Tarifas de bolsa/clearing de IBKR Tiered (`por_accion_extra`); deslizamiento por participación en volumen;
calendario real de bolsa (la sintética usa lunes a viernes); 60/40 como segundo benchmark; impuestos MX (libro
fiscal) fuera del equity; walk-forward/CPCV sobre el motor (hoy se corre una trayectoria completa).
