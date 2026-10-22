# `eslabon.validacion` — validación honesta (F6)

Particiones sin fuga, Sharpe/PSR/DSR, PBO y registro de intentos. Solo numpy/pandas. Base: López de Prado (AFML
cap. 7 y 12), Bailey y López de Prado (2012, 2014), Bailey, Borwein, López de Prado y Zhu (2017).

## Uso

```python
from eslabon.validacion import (CPCV, RegistroIntentos, dsr_de_retornos, linea_sharpe_minimo, pbo_cscv,
                                purged_kfold, sharpe_anualizado, walk_forward)

# Particiones (posiciones 0..n-1; horizonte = días que mira la etiqueta; embargo = observaciones tras la prueba)
for entrenamiento, prueba in walk_forward(n, n_entrenamiento=756, n_prueba=63, expandible=True, horizonte=5):
    ...
for entrenamiento, prueba in purged_kfold(n, 5, horizonte=5, embargo=10):
    ...
res = CPCV(n, n_grupos=6, k_prueba=2, horizonte=5, embargo=10).evaluar(estrategia)  # estrategia(tr, te) -> rend.
res.sharpes, res.resumen()          # distribución del Sharpe por trayectoria (5 trayectorias con 6/2)

# Registro de intentos (append-only) -> N real y varianza de los Sharpes
reg = RegistroIntentos("data/registro/intentos.jsonl")
reg.registrar("C1-trend", {"ventana": 200}, {"sharpe": sr_por_periodo, "sharpe_anual": sr_anual})
n = reg.contar()                    # todas las familias (D-019: N de TODAS las variantes probadas)
dsr = dsr_de_retornos(retornos, n_intentos=n, sharpes_intentos=reg.sharpes())

# PBO: matriz T x N con los rendimientos de todas las configuraciones probadas
pbo = pbo_cscv(matriz, n_bloques=16).pbo

print(linea_sharpe_minimo(n, anios=3))   # obligatorio en todo reporte
```

## Convenciones

- PSR/DSR y `sharpes_intentos` van **por periodo** (sin anualizar); la curtosis es **no excedente** (normal = 3).
- `sharpe_minimo_esperado(n, anios)` devuelve el Sharpe **anual** que da la suerte con N intentos (V = 1/años);
  reproduce la tabla de `docs/investigacion/14c` §A.2. `sharpe_minimo_para_dsr(n, anios, umbral)` da el Sharpe anual
  que exigiría el DSR (p. ej. N = 50, 3 años, DSR > 0.95 -> ~2.3, como advirtió la revisión, hallazgo 5).
- El registro cuenta configuraciones únicas por hash (re-correr la misma no suma); `unicos=False` cuenta filas.
- PBO usa por defecto el Sharpe por columna como métrica; acepta otra con `metrica=`.

## Pendiente

N efectivo por agrupamiento de correlación (ONC, López de Prado y Lewis 2019); bootstrap por bloques / SPA (`arch`);
verificar el ejemplo numérico del artículo del DSR contra el PDF (la prueba lo marca NO VERIFICADO).
