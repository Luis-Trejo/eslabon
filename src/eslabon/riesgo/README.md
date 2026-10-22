# `eslabon.riesgo` — gestor de riesgo (F8)

Librería determinista, sin dependencias de estrategias. Recibe **pesos objetivo** y devuelve, por instrumento, la
cantidad final **aprobada / recortada / rechazada** con motivos en español. Corre igual en backtest, en la Lambda de A
y en Fargate (B). Diseño: `docs/ARQUITECTURA.md` §7 y `docs/ARQUITECTURA-NUBE.md` §7.1.

## Uso

```python
from datetime import date, datetime
from eslabon.riesgo import (ContextoMercado, EstadoCuenta, EstadoInterruptores, Instrumento,
                            ParametrosRiesgo, evaluar, kill_switch_activo)

catalogo = {"SPY": Instrumento("SPY", tipo="etf", admite_fraccion=True),
            "NVDA": Instrumento("NVDA", tipo="accion", capa="L02", temas="cadena_ia")}
cuenta = EstadoCuenta(efectivo=10_000, posiciones={}, precios={"SPY": 700, "NVDA": 180},
                      capital_inicio_dia=10_000, maximo_historico=10_000, capital_inicial_experimento=10_000)
ctx = ContextoMercado(momento_ejecucion=datetime(2026, 10, 23, 9, 30),       # hora ET en que salen las órdenes
                      sesiones=(date(2026, 10, 22), date(2026, 10, 23)),       # calendario de la bolsa
                      ultima_fecha_dato={"SPY": date(2026, 10, 22), "NVDA": date(2026, 10, 22)})
kill, _ = kill_switch_activo("estado/")                                        # archivo KILL o RADAR_KILL=1
res = evaluar({"SPY": 0.5, "NVDA": 0.05}, cuenta, catalogo, ctx, ParametrosRiesgo(),
              EstadoInterruptores(kill_switch=kill, burbuja_activa=True), covarianza=cov_60d)
print(res.resumen())      # estado y motivos por instrumento
res.ordenes()             # {"SPY": +2.857142, "NVDA": +2}
```

`covarianza` es un `DataFrame` cuadrado (p. ej. 60 días de rendimientos) que incluye el benchmark (`SMH` por
defecto). Sin matriz válida, los aumentos se rechazan (`exigir_matriz_correlacion=True`).

## Controles y valores por defecto (`ParametrosRiesgo`)

| Control | Defecto | Efecto |
|---|---|---|
| Kill switch, calidad de datos, día sin sesión, cuenta inválida | — | No se opera (sin órdenes) |
| Pérdida diaria / drawdown / pérdida total del experimento | 2 % / 10 % / 15 % | No se opera |
| Datos viejos (> `max_sesiones_antiguedad` sesiones) y horario | 1 sesión; 09:30-16:00 ET por instrumento | Posición congelada |
| Fuera de catálogo, peso NaN, sin precio | — | Posición congelada |
| Cortos | prohibidos | Peso negativo -> 0 |
| Tipo, lista blanca, lista negra, `listas_negras` (incluye `NS-CMIC`) | etf y accion | Solo se permite reducir |
| Tope por posición | 20 % ETF, 5 % acción | Recorta |
| Tope por capa | 25 % (overrides por capa) | Recorta primero aumentos, luego proporcional |
| Tope por tema | `cadena_ia` 60 %; **30 % con H-IA5 activo** | Igual |
| Parejas con correlación > 0.90 | suma <= 30 % | Igual |
| Exposición bruta | <= 100 % (sin apalancamiento) | Igual |
| Órdenes por día | 20 | Rechaza aumentos excedentes (las reducciones siempre pasan y cuentan) |
| Acciones enteras / lote / fracción | trunca hacia abajo; 6 decimales | Nunca redondea hacia arriba |
| Valor mínimo de orden | 1.00 | Aumentos menores se rechazan |
| Correlación del portafolio vs `SMH` | <= 0.85 | Rechaza el aumento que más la empeora; si no basta, reduce lo más parecido al benchmark |

Los parámetros se cargan con `ParametrosRiesgo.desde_archivo("riesgo.json")` (YAML si hay PyYAML).

## Garantías

- Todos los controles posteriores a los globales **solo bajan pesos**, así que ninguno rompe uno anterior.
- Al final hay una verificación; si la salida viola un tope que no se explica por posiciones congeladas, lanza
  `ErrorGestorRiesgo` (nunca se ignora). Si un grupo queda excedido por posiciones congeladas, va en `alertas`.
- Pruebas: `tests/riesgo/` (unitarias + 10,000 casos de hypothesis + 1,000 secuencias de 10 días con choque
  simultáneo en todas las capas), con un verificador escrito aparte del gestor.

## Pendiente

Collar de precio (± 1 %) y cierre forzoso de B a las 15:45 viven en ejecución (F9); estado vivo en DynamoDB;
`senal_burbuja` solo implementa la condición de retorno a 2 años (bruto y neto), faltan las señales de GSY.
