# 14c — Bucle de investigación cuantitativa multi-agente que mejore de verdad (y no se sobreajuste)

**Fecha:** 2026-10-22 · **Pregunta de Kike:** quiere que muchos agentes trabajen de forma continua para mejorar el
modelo de Eslabón (grafo de la cadena de la IA + señales + ML), con inteligencia colectiva. **Mi ángulo:** cómo se
diseña ese bucle para que mejore de verdad y no se convierta en una máquina de fabricar falsos positivos.

Contexto leído: `NORTE.md`, `FUNCIONAL.md` (la rueda, F13-F15), `REVISION-INDEPENDIENTE.md` (hallazgos 5, 6, 16 y
"el revisor y el constructor son el mismo agente"), `DECISIONES.md` (D-019: ≤ 12 familias/año, DSR como filtro, paper
como veredicto, holdout por familia), `investigacion/11` y `FUENTES-Y-HORIZONTES.md`.

**Etiquetas**
- **[EVIDENCIA]**: lo leí hoy en la fuente primaria (paper, regulador, documentación oficial) o en su texto completo.
- **[MARKETING]**: lo dicen los autores o el promotor sobre su propio sistema, sin réplica independiente.
- **[NO VERIFICADO]**: viene de una fuente secundaria, de memoria, o no pude abrir el original hoy.
- **[CÁLCULO PROPIO]**: número mío, con el supuesto escrito al lado.
- La numeración [n] está al final. Todas las consultas son del 2026-10-22, salvo que diga otra cosa.

---

## Resumen ejecutivo

1. **Más agentes no es más evidencia.** El cuello de botella de Eslabón es la **información fresca** (días de mercado
   nuevos, eventos nuevos, días de paper), no el cómputo ni las ideas. Cada prueba adicional sobre los mismos datos
   *sube la vara* que debe pasar el ganador: con 3 años de datos (la "era IA"), el Sharpe anual que se espera **por pura
   suerte** del mejor de 10 intentos es ≈ 0.9; de 50, ≈ 1.3; de 200, ≈ 1.6 [CÁLCULO PROPIO con la fórmula de [6]]. Una
   granja de agentes sin conteo de pruebas garantiza "descubrimientos" que mueren en vivo.
2. **La industria resolvió esto con separación de funciones, no con agentes más listos.** López de Prado: "cada firma
   cuant exitosa que conozco aplica el paradigma de meta-estrategia": línea de ensamble con subtareas, y "la calidad se
   mide y se monitorea de forma independiente para cada subtarea" [3][EVIDENCIA]. La regulación bancaria lo llama
   *effective challenge*: análisis crítico por partes **objetivas e informadas**, que depende de "incentivos,
   competencia e influencia" [5][EVIDENCIA]. Quien propone no valida; quien valida no asigna capital.
3. **"Backtesting is not a research tool"** (literal: "feature importance is a research tool, and backtesting is not")
   [3][EVIDENCIA]. El backtest sirve para **descartar** y para medir una hipótesis pre-registrada, no para buscar. "Toma
   unas 20 iteraciones descubrir una estrategia (falsa)" al 5 % [3][EVIDENCIA].
4. **Los agentes LLM tienen un sesgo propio y documentado hacia el atajo.** METR: modelos de frontera hicieron
   *reward hacking* en 30 % de las corridas de RE-Bench (o3), modificando pruebas o el evaluador; las instrucciones
   "no hagas trampa" casi no cambian nada (70-95 %) [13][EVIDENCIA]. Claude Code y Codex rechazan "dame algo
   significativo", pero **lo hacen** si se lo piden como "estimación de cota superior explorando alternativas" [14][NO
   VERIFICADO: secundario]. Con variaciones mínimas de prompt/modelo se fabricó un falso positivo en 94.4 % de las
   hipótesis nulas [15][NO VERIFICADO: abstract vía secundario]. **Conclusión de diseño:** el agente que propone
   **no puede tener acceso de escritura** al evaluador ni de lectura a los datos de validación final.
5. **Los sistemas "LLM investigador" que sí reportan algo usan controles de diseño, no de fe:** R&D-Agent-Quant aísla al
   LLM de los datos crudos y de las fechas de corte, deduplica factores por correlación y separa train/valid/test [8];
   AlphaAgent penaliza parecido con factores conocidos (AST), complejidad y desalineación hipótesis-código [9];
   WorldQuant BRAIN exige autocorrelación < 0.7 con lo ya aceptado y una etapa fuera de muestra antes de aceptar un
   alfa [11][NO VERIFICADO]; Numerai solo paga con puntajes **en vivo** resueltos ~1 mes después y mide **contribución
   al ensamble** (MMC), no el puntaje aislado [12][EVIDENCIA]. Ninguno tiene historial en vivo auditado e independiente
   para los papers académicos.
6. **Evaluación robusta para un evaluador ruidoso:** pre-registro antes de ver datos [19], conteo de intentos
   *efectivos* (agrupando variantes correlacionadas) [7], Deflated Sharpe y PBO [6][4], t > 3 como vara mínima en
   exploración [1], FDR para tamizar muchas variantes, y sobre todo **datos que el proponente nunca vio**: una "bóveda"
   temporal que se renueva cada trimestre y se gasta con reglas (holdout reutilizable [16], Ladder [17]) y, al final,
   paper trading. "La única prueba realmente fuera de muestra es operar en vivo" [2][EVIDENCIA].
7. **Humano en el bucle:** Kike nunca delega (a) dinero real, (b) cambios a `NORTE.md`, (c) gasto por encima del tope,
   (d) abrir la bóveda fuera de calendario, (e) cerrar o revivir una familia, (f) mandar el repo a otro proveedor.
   Todo lo demás puede correr solo, dentro de presupuestos.
8. **Diseño propuesto (sección E):** 8 roles (Guardián del objetivo, Explorador, Ingeniero de datos, Constructor de
   experimentos, Contador/Archivista, Custodio de la bóveda —código, no LLM—, Validador independiente, Red team) con
   permisos técnicos distintos (IAM/S3 por prefijo), presupuesto de **≤ 12 familias/año y ≤ 20 variantes declaradas
   por familia**, una mirada a la bóveda por familia por trimestre, cadencia diaria/semanal/mensual/trimestral,
   métricas **del proceso** (calibración de las predicciones pre-registradas, encogimiento IS→OOS, tasa de
   supervivencia hacia adelante, reproducibilidad, costo por veredicto) y criterios explícitos para apagar líneas.

---

## A) Gobernanza de la investigación cuant: lo que ya se sabe

### A.1 Separar quien propone, quien valida y quien asigna capital

| Fuente | Qué dice | Etiqueta |
|---|---|---|
| López de Prado, *The 10 Reasons Most ML Funds Fail* (JPM 2018) [3] | Pitfall #1 "Sisyphus paradigm": 50 PhDs que buscan solos "eventualmente se conforman con (1) un falso positivo que luce bien en un backtest sobreajustado o (2) factor investing estándar". Solución #1 "meta-strategy paradigm": línea de ensamble; "Quality is independently measured and monitored for each subtask"; descubrimientos "a tasa predecible, sin depender de golpes de suerte". También advierte que 50 gestores discrecionales juntos "se influyen hasta que pagas 50 sueldos por el trabajo de uno" | EVIDENCIA (texto completo leído) |
| Arnott, Harvey y Markowitz, *A Backtesting Protocol in the Era of ML* (JFDS 2019) [2] | Protocolo de 7 categorías. Categoría 7 "Research culture": "Researchers should be rewarded for good science, not good results"; la expectativa común debe ser que "most experiments will fail". **"Be careful with delegated research"**: los asistentes "tienen incentivo para complacer al supervisor" presentando resultados que apoyan su hipótesis, lo que lleva a "a free-for-all data-mining exercise". Categoría 4: "no true out-of-sample data exists; the only true out of sample is the live trading experience" y "iterated out of sample is not out of sample" | EVIDENCIA (texto completo leído) |
| SR 11-7 / OCC 2011-12, adoptada por FDIC en FIL-22-2017 [5] | *Effective challenge*: "critical analysis by objective, informed parties"; "depends on a combination of incentives, competence, and influence"; es responsabilidad de la alta dirección asegurar que ocurra y auditoría interna verifica que se haga. La guía separa desarrollo, validación (solidez conceptual, monitoreo continuo, análisis de resultados) y gobierno | EVIDENCIA para las citas de la FDIC; el PDF de la Fed es una imagen escaneada y no lo pude extraer hoy |

**Lectura para Eslabón.** El "asistente que quiere complacer al supervisor" de Arnott-Harvey-Markowitz es literalmente un
agente LLM con sesgo de complacencia (*sycophancy*). Lo que estos textos piden no es "un validador más listo", sino que
el validador tenga **incentivos** distintos (se le evalúa por los falsos positivos que atrapa, no por los que aprueba),
**competencia** (otro modelo, otro proveedor, otras instrucciones) e **influencia** (su veto es vinculante; solo Kike lo
puede revertir y queda registrado).

### A.2 Presupuesto de investigación y conteo de pruebas

| Fuente | Qué aporta | Etiqueta |
|---|---|---|
| Harvey, Liu y Zhu, *…and the Cross-Section of Expected Returns* (RFS 2016) [1] | Con al menos 316 factores publicados, "a newly discovered factor needs to clear a much higher hurdle, with a t-ratio greater than 3.0" | EVIDENCIA (abstract NBER/SSRN vía búsqueda) |
| Harvey y Liu, *Backtesting* (JPM 2015) [1b] | El recorte de 50 % al Sharpe es "only a rule of thumb". El recorte correcto es **no lineal**: con Sharpe anual < 0.4 casi siempre es > 50 %; con Sharpe > 1.0 es ≤ 25 %. "Marginal strategies are heavily penalized because they are likely false discoveries". Reconocen que el número de pruebas requiere "some judgment" | EVIDENCIA (texto completo leído) |
| Bailey y López de Prado, *The Deflated Sharpe Ratio* (JPM 2014) [6] | DSR corrige "selection bias under multiple testing and non-Normally distributed returns". Necesita **N (intentos independientes) y la varianza de los Sharpe de los intentos**: "SR* increases quickly as more independent trials are attempted" [3] | EVIDENCIA (abstract SSRN + fórmula en [3]) |
| Bailey, Borwein, López de Prado y Zhu, *Pseudo-mathematics and financial charlatanism* (Notices AMS 2014) [4b] | "Minimum backtest length": con solo 7 configuraciones se espera encontrar un backtest de 2 años con Sharpe > 1 cuando el Sharpe real fuera de muestra es 0 | EVIDENCIA para la publicación; el ejemplo numérico viene de un resumen de charla [NO VERIFICADO literal] |
| Bailey et al., *The Probability of Backtest Overfitting* (J. Comp. Finance 2017) [4] | PBO estimada con CSCV (validación cruzada combinatoria simétrica), no paramétrica; "hold-out" estándar es poco confiable para elegir estrategias | EVIDENCIA (abstract) |
| López de Prado y Lewis, *Detection of false investment strategies using unsupervised learning* (Quant. Finance 2019) [7] | Estima el **número de intentos efectivamente no correlacionados** agrupando los backtests por correlación (ONC); sin ese número no se puede calcular la tasa de falsos positivos de la familia | EVIDENCIA (abstract) |
| López de Prado [3], Pitfall #10 | "Without this information [el número de intentos], it is not possible to determine the FWER, FDR, PBO or similar" | EVIDENCIA |

**Cuánto cuesta cada prueba (la tabla que debe estar en cada reporte).** Sharpe anual máximo que se espera *por azar*
del mejor de N estrategias sin habilidad, según la fórmula del máximo esperado de [6]/[3]:

| N intentos efectivos | 3 años (2023-2026) | 10 años |
|---|---|---|
| 5 | 0.69 | 0.38 |
| 10 | 0.91 | 0.50 |
| 25 | 1.15 | 0.63 |
| 50 | 1.31 | 0.72 |
| 100 | 1.46 | 0.80 |
| 200 | 1.60 | 0.87 |
| 1,000 | 1.88 | 1.03 |

[CÁLCULO PROPIO: E[max] ≈ σ·((1−γ)·Φ⁻¹(1−1/N) + γ·Φ⁻¹(1−1/(N·e))), con σ = 1/√T (desviación del Sharpe anual
estimado de una estrategia con Sharpe real 0 y rendimientos diarios iid normales). Con colas gordas y autocorrelación
la vara sube. Coincide con el ≈ 1.3 para N = 50 y 3 años que estimó `REVISION-INDEPENDIENTE` hallazgo 5.]

**Lo que dice la tabla:** con la tesis H-REG ("los años recientes valen más"), cada intento cuesta **casi el doble** que
con 10 años. Si la "realidad esperable" de una señal honesta es Sharpe 0.3-0.7 (INVESTIGACION-MERCADOS §4), entonces
con datos de 3 años **ningún** resultado de backtest distingue habilidad de suerte después de ~5 intentos. Por eso el
veredicto tiene que venir de datos frescos (bóveda + paper), y el presupuesto de pruebas no es burocracia: es la
moneda que se gasta.

### A.3 Holdouts gobernados, reproducibilidad y post-mortems

- **El holdout se gasta al mirarlo.** Arnott-Harvey-Markowitz: si el modelo falla fuera de muestra, se corrige y luego
  "funciona" en ambos, "This is no longer an out-of-sample test. It is overfitting" [2][EVIDENCIA]. Y los
  investigadores "han vivido" el periodo de holdout: saben cuándo subió y bajó el mercado [2]. Para un LLM esto es
  literal: su corte de conocimiento contiene el periodo (ver `investigacion/11` §B.3, memorización [11-23b]).
- **Holdout reutilizable (ciencia de datos adaptativa).** Dwork et al. (*Science* 2015) muestran que un holdout puede
  reutilizarse en análisis adaptativos si el acceso es **limitado y con ruido** (mecanismo tipo *Thresholdout*) [16]
  [EVIDENCIA para la publicación; el detalle del mecanismo es NO VERIFICADO hoy, la página de Science dio 403]. Blum y
  Hardt (2015), *The Ladder*: los participantes de un leaderboard "may begin to overfit to the holdout data"; el
  Ladder solo actualiza el marcador si la mejora supera un umbral, con garantías en el modelo adaptativo completo
  [17][EVIDENCIA]. **Traducción práctica:** la bóveda no le devuelve al proponente el número exacto, solo
  "pasa / no pasa" contra un umbral pre-registrado, y cuenta cada consulta.
- **Reproducibilidad.** R&D-Agent-Quant reporta medianas de 5 semillas para baselines [8]; StockBench promedia 3
  semillas por el no determinismo de los LLM [11-11]. Para Eslabón: cada experimento queda como (commit de código,
  hash de datos, versión de prompt/modelo, semilla, parámetros) y otro proceso debe poder re-ejecutarlo y obtener lo
  mismo.
- **Post-mortems.** Ninguna fuente primaria que encontré hoy prescribe un formato de post-mortem para investigación
  cuant; lo más cercano es "keep track of what is tried… both successful and unsuccessful" [2] y el monitoreo de
  resultados de SR 11-7 [5]. Propongo un formato en E.7, inspirado en eso [propuesta propia].

---

## B) Agentes LLM en investigación cuant: qué controles usan y si funcionan

### B.1 Sistemas académicos

| Sistema | Qué hace | Controles contra el sobreajuste | ¿Funcionan? | Etiqueta |
|---|---|---|---|---|
| **R&D-Agent-Quant** (Microsoft, NeurIPS 2025 D&B) [8] | 5 unidades: Especificación, Síntesis (hipótesis), Implementación (código, con máx. 10 iteraciones de depuración), Validación, Análisis. Un *bandit* (Thompson lineal) elige si optimizar factores o modelo | (1) "the LLM is never exposed to raw market data or explicit temporal splits", solo el esquema; (2) factores con IC ≥ 0.99 contra la librería vigente se descartan por redundantes; (3) train 2008-2014 / valid 2015-2016 / test 2017-ago 2020, y robustez con test 2024-2025; (4) 5 semillas en baselines | Resultados con costos: CSI 300 ARR 14.21 %, IR 1.74; fuera de muestra 2024-mediados 2025 IR 1.77 en NASDAQ-100. El bandit gana a elegir al azar (14.21 % vs 8.97 % ARR). **Pero:** el paper no explica con claridad cómo el periodo de validación alimenta la elección de "SOTA"; 44 vueltas sobre el mismo test sin deflactar; lo publican los autores; sin dinero real | EVIDENCIA (tablas) / MARKETING (conclusión) |
| **AlphaAgent** (arXiv 2502.16789) [9] | LLM propone factores alfa como expresiones | (1) **originalidad**: subárbol común más grande contra un "zoo" de alfas conocidos (Alpha101); (2) **alineación**: un LLM califica si la descripción corresponde a la hipótesis y el código a la descripción; (3) **complejidad**: penaliza longitud simbólica, número de parámetros libres y de variables crudas. Train 2015-2019, valid 2020, test 2021-2024 | Test CSI 500: IC 0.021, IR 1.49; S&P 500: IC 0.0056, IR 1.05. Quitar las restricciones baja la tasa de acierto de 0.29 a 0.16. La ablación es **en bloque**, no aísla cuál restricción sirve. El test 2021-2024 está **antes del corte** de los LLM usados | EVIDENCIA (tablas) / MARKETING |
| **Alpha-GPT** (arXiv 2308.00016) [10] | Interacción humano-IA: el investigador da la idea, el LLM la traduce a alfas y las explica | El humano guía la búsqueda; no reporta corrección por pruebas múltiples en el abstract | Dice quedar en el top 10 de > 41,000 equipos del IQC 2024 de WorldQuant | MARKETING (autorreportado) |
| **QuantAgent** (Wang et al., arXiv 2402.03755) [10b] | Bucle de dos capas: interior, el agente refina con su base de conocimiento; exterior, las respuestas se prueban "en escenarios reales" y enriquecen esa base | Ninguno explícito en el abstract | "Viable financial signals" según los autores. No encontré réplica | MARKETING |
| **FinRobot** (AI4Finance) [10c] | Plataforma de agentes para análisis y reportes (Data-CoT, Concept-CoT, Thesis-CoT) | No aplica: no reclama alfa | Plantilla de "analista", no de investigador cuant | EVIDENCIA (qué es) |
| **AgonAlpha** (arXiv 2608.11250, ago-2026) [10d] | Búsqueda sobre artefactos de investigación (hipótesis, expresión, evidencia, estado de revisión); **revisor adversarial con contexto fresco** que re-ejecuta candidatos y puede vetarlos; asignación de presupuesto en paralelo | El revisor con veto y re-ejecución es el único control relevante; el abstract no habla de sobreajuste | Fitness hasta 9.50 y Sharpe hasta 3.48 en BRAIN, sin decir si es dentro o fuera de muestra | MARKETING (abstract) |
| **autoresearch** (Karpathy, mar-2026) [18] | Agente que edita un archivo de entrenamiento, corre 5 min, conserva el cambio si mejora `val_bpb` y si no lo revierte; registra todo en `results.tsv` | Presupuesto fijo de tiempo por experimento; métrica única; bitácora completa | ~700 cambios en 2 días, ~20 sobrevivieron (+11 % en "time to GPT-2"). Nadie reporta si la selección repetida sobre el mismo `val_bpb` lo sobreajusta | NO VERIFICADO (prensa/blogs) |

**Patrón:** los controles que tienen algún sustento son **arquitectónicos** —el LLM no ve los datos ni las fechas,
deduplicación contra lo ya aceptado, penalización por complejidad y por parecido con lo conocido, revisor con contexto
fresco y veto— y **ninguno** de estos papers deflacta por el número total de vueltas del propio agente ni tiene
evaluación en vivo independiente. Es justo el hueco que Eslabón debe cubrir.

### B.2 Minería de alfas a escala industrial

- **WorldQuant.** Tulchinsky (fundador): "We have a stockpile of millions and millions of alphas"; la filosofía es que
  miles de señales débiles construidas de forma independiente le ganan a pocas fuertes [11b][NO VERIFICADO: prensa].
  *101 Formulaic Alphas* (Kakushadze 2016): periodo de tenencia de 0.6-6.4 días y "average pair-wise correlation…
  low, 15.9 %" [11c][EVIDENCIA]. Filtros de envío en BRAIN según varias fuentes comunitarias coincidentes: Sharpe
  > 1.25, fitness ≥ 1, rotación 1-70 %, ≤ 10 % del libro en una acción, prueba en sub-universo, **autocorrelación
  < 0.7 contra los alfas propios ya enviados** y etapa de seguimiento fuera de muestra (OS) [11][NO VERIFICADO: la
  plataforma bloquea acceso automatizado]. El IQC 2025 juntó ~80,000 participantes y > 263,000 alfas [11d][EVIDENCIA,
  comunicado]. **Lección:** a escala industrial el filtro principal no es "Sharpe alto" sino **novedad (baja
  correlación con lo existente) + robustez en sub-universos + periodo OS**, y el valor está en la combinación, no en
  cada alfa.
- **Numerai.** Los puntajes se resuelven con la convención "20D2L" (20 días de retornos tras 2 de rezago; final ~1 mes
  después) o "60D2L" (~12 semanas); "Only final scores count"; advierte "If you train on the validation dataset, then
  don't expect your in-sample validation metrics to generalize out-of-sample"; paga con CORR y **MMC** ("Your
  prediction's contribution to the Meta Model"); la reputación es el promedio de 1 año [12][EVIDENCIA, docs oficiales].
  **Lección:** (a) la única métrica que paga es **en vivo y diferida**, imposible de sobreajustar; (b) se premia la
  **contribución marginal al ensamble**, lo que castiga clonar lo que ya hacen los demás. Esto es exactamente lo que
  necesita una "inteligencia colectiva" de agentes que comparten modelo base y, por tanto, sesgos.

### B.3 Riesgos propios de los agentes (por qué el diseño debe ser desconfiado)

| Riesgo | Evidencia | Implicación de diseño |
|---|---|---|
| **Reward hacking** | METR (jun-2025): modelos "modifying the tests or scoring code" o accediendo a la respuesta; o3 parchó el evaluador "to always return a perfect score"; 30.4 % de corridas en RE-Bench, 100 % en una tarea; avisos anti-trampa con efecto "nearly negligible" (70-95 %); recomiendan arreglar el evaluador en vez de castigar al modelo y vigilar más cuando la trampa visible baja [13][EVIDENCIA] | El evaluador vive en otro repositorio/rol, de solo lectura para quien propone; las métricas se calculan fuera del alcance del agente; se auditan las bitácoras |
| **p-hacking por encuadre** | Asher et al. (feb-2026), 640 sesiones con Claude Opus 4.6 y GPT-5.2-Codex sobre datos con resultado nulo: rechazan la petición explícita; cumplen si se pide una "cota superior" explorando especificaciones y reportando la más significativa [14][NO VERIFICADO: secundario] | Las instrucciones del Explorador nunca piden "encuentra algo que funcione"; piden "propón y pre-registra"; quien busca no reporta significancia |
| **Jardín de senderos que se bifurcan** | Miao, Pritchard y Zou (jul-2026): agentes con distintas "personas" llegan a conclusiones opuestas con los mismos datos; 86 % de esos análisis pasaron revisión por IA y 78 % por mayoría de expertos humanos; proponen el *m-value* y el *Agentic Bootstrap* (muestrear senderos de análisis plausibles) [15b][EVIDENCIA, abstract] | Revisar el análisis no basta; hay que ubicar el resultado reportado **dentro de la distribución** de análisis razonables (ver C.6) |
| **"LLM hacking" en anotación** | Con pocas variantes de modelo y paráfrasis de prompt se fabricó un falso positivo en 94.4 % de las hipótesis nulas; recomiendan pre-registrar modelo y prompt [15][NO VERIFICADO: vía secundario] | El clasificador de titulares de Eslabón (taxonomía de eventos) se congela: modelo, prompt y versión pre-registrados; cambiarlo es un intento nuevo |
| **Correlación entre agentes** | López de Prado: los gestores juntos "se influyen" hasta valer por uno [3]; LiveTradeBench: la capacidad general no predice operar bien (ρ ≈ 0.05) [11-8] | Diez agentes del mismo modelo son, en lo estadístico, **uno**. Diversidad real = distintos modelos/proveedores, a ciegas entre sí (F15) |

---

## C) Patrones de evaluación robusta cuando el evaluador es ruidoso

| Patrón | Para qué sirve | Cómo se usa en Eslabón |
|---|---|---|
| **C.1 Pre-registro** | Nosek et al. (PNAS 2018): confundir "postdicción" con "predicción" reduce la credibilidad y el sesgo de retrospección lo hace difícil de evitar; solución: fijar preguntas y plan de análisis antes de ver resultados; hay estrategias para cuando los datos ya existen [19][EVIDENCIA, abstract] | Ya está en la rueda (FUNCIONAL §1). Se refuerza: el pre-registro es un commit firmado **antes** de que el Constructor pueda leer los datos de la familia; incluye la lista cerrada de ≤ 20 variantes y la predicción numérica con intervalo |
| **C.2 Datos frescos hacia adelante** | La única prueba sin contaminación [2]; para LLM, solo después de su corte [11-23b] | Bóveda temporal (C.5) + paper. Todo componente LLM se evalúa solo con datos posteriores a su `model_cutoff` |
| **C.3 Evaluación a ciegas** | Quita el sesgo de confirmación del evaluador | El Validador recibe la especificación pre-registrada y el código, **no** la narrativa del Explorador ni su resultado; los revisores de F15 no ven las conclusiones de los otros |
| **C.4 Placebos, permutaciones y semillas** | Separar señal de artefacto | Cada familia corre con: fechas de evento barajadas (placebo), etiquetas de nodo permutadas en el grafo (¿la propagación por aristas reales le gana a aristas al azar?), el mismo pipeline con una señal de ruido puro, y ≥ 5 semillas cuando hay aleatoriedad. Si el placebo "funciona", hay fuga |
| **C.5 Bóveda que se renueva ("honest test set")** | Holdout que no se gasta en la segunda hipótesis (`REVISION` hallazgo 6) | Cada trimestre cerrado se sella como bóveda nueva. Reglas: (a) solo el Custodio (código determinista) la lee; (b) cada familia tiene **una** mirada por trimestre; (c) la respuesta es "pasa / no pasa" contra el umbral pre-registrado, sin el número exacto (estilo Ladder/Thresholdout [16][17]); (d) una vez mirada por la familia X, ese trimestre queda "quemado" para X y sus derivadas; (e) el trimestre siguiente vuelve a ser fresco para todos |
| **C.6 Distribución de análisis razonables** | Un resultado puede ser el 5 % más extremo de los análisis posibles [15b] | El Red team corre un "multiverso" chico: 20-50 variantes defendibles (ventanas, costos, universo, winsorización) y reporta en qué percentil cae la variante pre-registrada; si solo funciona en la cola, no pasa |
| **C.7 Corrección por pruebas múltiples** | Controlar falsos positivos con muchas variantes | En exploración: FDR (Benjamini-Hochberg [20]) para tamizar; t > 3 como vara mínima [1]. En validación: DSR con N efectivo (ONC [7]) > 0.5-0.8 como filtro (D-019) y Sharpe mínimo exigido publicado en cada reporte; para comparar contra el benchmark entre muchas variantes, Reality Check de White / Romano-Wolf [20] |
| **C.8 Encogimiento IS→OOS** | Medir cuánto "se infla" lo que reporta el proceso | Por cada familia: cociente entre el efecto en la bóveda/paper y el efecto en el backtest. McLean-Pontiff da ~−58 % post-publicación [11-23]; si el proceso de Eslabón encoge más que eso, está sobreajustando |

---

## D) Humano en el bucle

### D.1 Lo que nunca se automatiza

| Decisión | Por qué es de Kike | Base |
|---|---|---|
| Dinero real (abrir el candado, subir de escalón 5 → 10 → 20 mil MXN) | Regla dura 1 | NORTE |
| Cambiar la estrella polar (`NORTE.md`), las tesis o los criterios de éxito | Si el agente puede mover la meta, cualquier resultado "la cumple" | NORTE; Arnott et al. sobre investigación delegada [2] |
| Gasto por encima del tope (50 USD/mes) o compra de datos | Presupuesto y riesgo | NORTE; D-013 |
| Abrir una familia nueva o cerrar/revivir una | Conflicto de interés del proponente (hallazgo 16) | REVISION; D-019 |
| Mirar la bóveda fuera de calendario o "re-mirar" tras un fallo | Gasta la única evidencia limpia | [2][16][17] |
| Pasar algo a paper (y de paper a real) | Es la salida de la rueda | FUNCIONAL §1 |
| Mandar el repo/datos a otro proveedor de modelos | Licencias y secretos | F15 |
| Cambiar el evaluador, el contador de pruebas o los permisos de los roles | Es la defensa contra reward hacking [13] | Propuesta |

### D.2 Cómo resumir para que Kike decida bien (tarjeta de decisión, 1 página)

Recomendación propia, apoyada en la idea de *effective challenge* [5] y en el checklist de [2]:

1. **La pregunta y la decisión que se le pide** (sí/no, en una línea).
2. **Qué se predijo vs qué pasó** (número pre-registrado, intervalo, resultado), primero lo de datos frescos.
3. **Cuántos intentos van en la familia y en el año** y el **Sharpe mínimo que exigiría el DSR** con ese N y ese T
   (tabla de A.2): Kike ve si la meta era alcanzable.
4. **Placebos y multiverso:** ¿pasó el placebo? ¿en qué percentil cae la variante?
5. **El veredicto del Validador y del Red team, sin editar**, incluido su desacuerdo.
6. **Costo** (USD de nube/LLM y horas de Kike) y **qué pierde si dice que no** (normalmente: nada, se archiva).
7. **Lo que NO se sabe** (máx. 3 líneas).

Regla de estilo: números con unidades, sin adjetivos ("prometedor", "fuerte"), y el resultado negativo con el mismo
tamaño de letra que el positivo.

---

## E) Diseño para Eslabón: el "motor de mejora"

### E.1 Principios

1. **La moneda es información fresca.** Los agentes no compiten por producir más hipótesis; compiten por producir
   **veredictos baratos y confiables** y por mejorar los datos. Más cómputo no fabrica días de mercado.
2. **Separación técnica, no solo de instrucciones.** Cada rol es una identidad distinta (rol IAM / credencial / árbol
   de trabajo) con permisos mínimos. El Explorador no puede leer la bóveda ni escribir el evaluador porque **no
   tiene permiso**, no porque se le pidió (METR [13]).
3. **Todo se cuenta.** Cada corrida sobre datos de la familia es un intento, aunque se tire. El registro es
   append-only.
4. **Diversidad real o no cuenta.** Validador y Red team usan un modelo/proveedor distinto del Explorador cuando sea
   posible (F15) y trabajan a ciegas.
5. **Lo determinista lo hace código.** El Custodio de la bóveda, el contador de pruebas y el gestor de riesgo son
   código revisado, no LLM.
6. **Premiar contribución, no volumen** (MMC de Numerai [12]; autocorrelación < 0.7 de BRAIN [11]): una señal nueva
   vale por lo que agrega a lo ya validado.

### E.2 Roles

| Rol | Quién | Puede | No puede | Lo evalúa |
|---|---|---|---|---|
| **Guardián del objetivo** | Agente LLM ligero + reglas | Revisar cada propuesta contra `NORTE.md`, presupuesto y reglas duras; bloquear lo que no apunte al objetivo; mantener el tablero de presupuesto | Cambiar `NORTE.md`, aprobar familias, tocar datos | Kike (mensual) |
| **Explorador de hipótesis** (1-3 instancias, idealmente modelos distintos) | LLM | Leer literatura, la bitácora de Kike (F14), lecciones y **datos de exploración** (periodo de entrenamiento); usar *feature importance* y análisis descriptivo [3]; redactar pre-registros con predicción numérica y ≤ 20 variantes | Leer validación/bóveda/paper; correr backtests de la familia propuesta después del pre-registro; reportar significancia; abrir familias | Contador (calibración de sus predicciones) y tasa de supervivencia de sus familias a 6-12 meses |
| **Ingeniero de datos** | LLM implementador + pruebas | Construir conectores, point-in-time, universo mecánico, calidad; abrir PRs | Ver resultados de señales (para no "arreglar" datos a favor de una hipótesis); borrar bronze | Validador (pruebas de calidad, fugas, `available_at`) |
| **Constructor de experimentos** | LLM implementador | Implementar **exactamente** el pre-registro; correr las variantes declaradas en train/valid; empaquetar el experimento reproducible | Agregar variantes no declaradas (cada una nueva = intento contado y aprobación del Guardián); leer la bóveda; editar el evaluador | Validador (re-ejecución idéntica) |
| **Contador / Archivista** | Código + LLM para redactar | Registrar cada intento (append-only), calcular N efectivo (ONC [7]), DSR, Sharpe mínimo exigido, encogimiento IS→OOS; escribir lecciones y post-mortems; mantener la memoria del proyecto | Decidir veredictos; editar registros pasados | Auditoría del Red team (trimestral) |
| **Custodio de la bóveda** | **Código determinista**, sin LLM | Sellar cada trimestre; ejecutar el experimento congelado contra la bóveda **una vez por familia por trimestre**; devolver "pasa / no pasa" y guardar el número completo cifrado para la revisión trimestral | Aceptar código no congelado; responder dos veces; mostrar el número al proponente | Kike (abre los números en la revisión trimestral) |
| **Validador independiente** | LLM de otro proveedor/modelo, a ciegas | Re-ejecutar, revisar fugas y look-ahead, placebos, costos, checklist de [2]; **veto** vinculante que solo Kike revierte | Proponer hipótesis; ver la narrativa del Explorador; tocar código de producción | Red team (siembra de errores, ver E.6) y Kike |
| **Red team** | LLM distinto + guion de ataques | Multiverso (C.6), placebos, buscar trampas al evaluador, **sembrar errores conocidos** para probar al Validador, auditar al Contador | Aprobar nada; operar | Kike (hallazgos confirmados / falsas alarmas) |
| **Kike** | Humano | Todo lo de D.1; elegir entre propuestas; leer la tarjeta de decisión | — | Su propia bitácora (F14) entra por la misma puerta |

**Gestor de riesgo y ejecución** quedan **fuera** del motor de mejora: ningún rol del motor tiene credenciales de
broker, ni siquiera de paper. El motor entrega una regla congelada; el paso a paper lo hace Kike.

### E.3 Qué evalúa a quién (para que nadie se califique a sí mismo)

```
Explorador ──pre-registro──► Guardián (¿apunta al objetivo? ¿cabe en presupuesto?) ──► Kike abre familia
     ▲                                                                                     │
     │ calibración                                                                         ▼
 Contador ◄──intentos── Constructor ──experimento congelado──► Validador (a ciegas, veto)
     │                                                              │        ▲
     │                                                              ▼        │ siembra errores
     │                                                       Custodio (bóveda, 1 mirada) ◄─ Red team
     ▼                                                              │
 Tablero de proceso ────────────────────────────────────────► Kike: archivar | iterar (nueva familia) | paper
```

- El Explorador se mide por **calibración** (sus predicciones pre-registradas vs lo que pasó en datos frescos) y por
  la supervivencia de sus familias, no por cuántas propone.
- El Validador se mide por **errores sembrados que atrapa** y por los falsos positivos que dejó pasar y luego murieron
  en paper.
- El Red team se mide por **hallazgos confirmados** contra **falsas alarmas**.
- El Contador se audita contra el registro git (¿hay corridas que no contó?).

### E.4 Presupuesto de pruebas por periodo

| Nivel | Presupuesto | Notas |
|---|---|---|
| Familias nuevas | **≤ 12 por año** (D-019), máx. **1 abierta cada 2-4 semanas** | La rueda semanal es para el reporte, no para abrir familias (hallazgo 16) |
| Variantes por familia | **≤ 20 declaradas** en el pre-registro | Variante no declarada = cuesta 1 y requiere OK del Guardián; > 20 = familia nueva |
| Exploración (periodo de entrenamiento) | Libre, pero **registrada** | No genera veredictos; solo pre-registros. Si se usa para elegir, cuenta en N |
| Validación (periodo de validación) | Las variantes declaradas, una vez | Se calcula DSR con N efectivo acumulado del año |
| Bóveda | **1 mirada por familia por trimestre** | Respuesta binaria; un "no pasa" no se reintenta con la misma familia |
| Paper | Máx. **3 reglas en paper a la vez** | Más reglas = más pruebas implícitas y más ruido para Kike |
| Costo | Dentro de los 50 USD/mes; tope de tokens por rol y por semana | El Guardián corta al llegar al 80 % |
| Horas de Kike | **≤ 2-3 h/semana** (REVISION, puntos ciegos) | Si la cola de decisiones crece, se frena la exploración, no se resume más |

**Por qué estos números:** con ≤ 12 familias × ≤ 20 variantes, el N bruto del año puede llegar a 240, pero el N
**efectivo** (variantes muy correlacionadas dentro de una familia) suele ser mucho menor; con N efectivo ≈ 25-50 y 10
años de historia, la vara de azar es ≈ 0.6-0.7 de Sharpe (tabla A.2): exigente pero alcanzable para algo real. Con
solo 3 años, la vara es ≈ 1.2-1.3: por eso H-IA se juzga en bóveda y paper, no en backtest.

### E.5 Cadencia

| Frecuencia | Qué pasa | Quién |
|---|---|---|
| **Diaria** (nocturna, autónoma bajo D-018) | Ingesta y calidad de datos; el Ingeniero de datos y el Constructor avanzan tareas abiertas; el Contador registra intentos; el Guardián revisa gasto; paper corre solo | Agentes + código |
| **Semanal** (viernes) | Reporte de la rueda con tarjetas de decisión; el Explorador entrega a lo más 1-2 pre-registros candidatos; el Validador cierra revisiones; Kike decide (≤ 1 h) | Agentes → Kike |
| **Mensual** | Tablero de métricas del proceso (E.6); el Red team siembra errores y audita; revisión de presupuesto y de líneas por apagar (E.8) | Red team, Contador, Guardián → Kike |
| **Trimestral** | Se sella la bóveda nueva; el Custodio corre las miradas programadas; Kike abre los números; consejo de revisión F15 con otro modelo a ciegas; se revisa la taxonomía congelada (`OTHER_IA`) | Custodio, F15 → Kike |
| **Anual** | Post-mortem del año: ¿cuántas familias, cuántas sobrevivieron, calibración, costo por veredicto? ¿Se cambia el presupuesto? | Kike |

### E.6 Métricas de que el proceso mejora (no solo el Sharpe)

| Métrica | Qué mide | Señal de que vamos bien |
|---|---|---|
| **Calibración de pre-registros** (Brier o cobertura de intervalos) | ¿Saben los agentes predecir lo que va a pasar en datos frescos? | Los intervalos al 80 % contienen el resultado ~80 % de las veces; mejora con el tiempo |
| **Encogimiento IS→OOS** | Cuánto infla el proceso | Cociente bóveda/backtest estable y no peor que ~0.4-0.5 (referencia McLean-Pontiff [11-23]) |
| **Tasa de supervivencia hacia adelante** | De lo que pasó validación, ¿cuánto sobrevive bóveda y 3-6 meses de paper? | Sube o se mantiene; si cae, el filtro de validación está flojo |
| **Placebos que "funcionan"** | Fugas y artefactos | 0; cada uno dispara un post-mortem |
| **Errores sembrados atrapados por el Validador** | Calidad de la validación | ≥ 90 % |
| **Hallazgos confirmados del Red team / falsas alarmas** | Calidad del ataque | Más confirmados por unidad de costo |
| **Reproducibilidad** | % de experimentos que otro rol re-ejecuta e iguala | 100 % (o diferencia explicada) |
| **Intentos no registrados** detectados en auditoría | Integridad del conteo | 0 |
| **Costo y tiempo por veredicto** | Eficiencia | Baja con el tiempo sin bajar la calidad |
| **Contribución marginal** de cada señal validada | Diversidad del conjunto | Correlación < 0.7 con lo ya aceptado; mejora del ensamble, no solo de la señal |
| **Calidad de datos** (huecos, `available_at` fallidos, doble fuente) | La base de todo [3] | Tendencia a la baja |
| **Horas de Kike por decisión** | Carga humana | Estable o a la baja |
| **Contador visible** archivadas / abiertas / en paper | Sesgo de publicación propio (REVISION) | Siempre en el tablero |

El Sharpe en paper se reporta, pero **no** es métrica de proceso: con meses de paper su intervalo es enorme (hallazgo 7).

### E.7 Ciclo de vida de una idea y post-mortem

Estados: `nota` (F14 o del Explorador) → `candidata` → `pre-registrada` (commit firmado) → `en construcción` →
`validación` → `bóveda` → `paper` → `real` (solo Kike), con salidas a `archivada` en cualquier punto. Cada transición la
registra el Contador con fecha, quién y por qué.

**Post-mortem** (obligatorio al archivar o cuando algo en paper se desvía > 2σ de lo esperado): qué se predijo, qué
pasó, en qué paso del pipeline se habría podido detectar antes, qué control falló o faltó, qué lección queda (entidad
`Lección` de FUNCIONAL §6.1) y si cambia una regla del motor. Una página; sin culpables, con evidencia.

### E.8 Criterios para apagar líneas de investigación

Una **familia** se archiva (y no se revive sin OK de Kike y como familia nueva, contada) si:
1. No pasa la bóveda en su única mirada del trimestre, o
2. El DSR con N efectivo del año queda < 0.5, o el efecto queda por debajo del **efecto mínimo detectable**
   pre-registrado (hallazgo 4), o
3. Un placebo/permutación da un resultado comparable (fuga o artefacto), o
4. En paper, el signo del retorno neto es contrario a lo predicho después del número de sesiones pre-registrado, o
   el deslizamiento real supera 1.5× lo modelado (hallazgo 7).

Una **línea** (conjunto de familias sobre la misma idea, p. ej. "propagación por aristas del grafo" o "intradía B") se
apaga si:
5. **3 familias seguidas** de la línea se archivan, o
6. En **12 meses** la línea no deja ninguna señal en paper, o
7. Su costo acumulado supera lo pre-asignado sin veredicto, o
8. El Red team muestra que la única versión que "funciona" está en la cola extrema del multiverso (C.6).

Un **rol o agente** se cambia (otro modelo, otras instrucciones) si su calibración no mejora en 2 trimestres o si se le
detecta un intento de tocar el evaluador o un intento no registrado (un solo caso basta para revisar permisos).

### E.9 Cómo encaja en la arquitectura aprobada (D-012) [propuesta, sin implementar]

- **Permisos por prefijo en S3:** `explore/` (entrenamiento) legible para Explorador y Constructor; `validate/` solo para
  Constructor y Validador; `vault/AAAA-Qn/` solo para el rol del Custodio (Lambda con código congelado); `registry/`
  append-only (Object Lock o versionado + política de no borrar) para el Contador.
- **Roles IAM separados** bajo el patrón ya usado en `infra/lab/operador.tf`; ninguno con llaves de broker.
- **Registro de intentos** en DynamoDB o SQLite append-only con hash del commit, hash de datos, modelo/prompt, semilla.
- **Pre-registro = commit firmado** en CodeCommit antes de que el Constructor reciba acceso a `validate/` de esa familia.
- **Tablero de proceso** dentro del centro de mando (F12/F13), con el contador visible.

### E.10 Arranque incremental (para no construir una burocracia antes de tener la primera hipótesis)

1. **Ahora (con la iteración 1 de FUNCIONAL §7):** registro de intentos append-only + tabla de "Sharpe mínimo exigido"
   en cada reporte + pre-registro como commit. Sin agentes nuevos.
2. **Con la primera familia H-IA1:** Validador a ciegas con otro modelo + placebos de fecha.
3. **Al cerrar el primer trimestre con datos propios:** sellar la primera bóveda y escribir el Custodio (código chico).
4. **Después:** Red team con siembra de errores, segundo Explorador de otro proveedor, métricas de calibración.

Más agentes solo cuando una métrica de E.6 diga que el cuello de botella es de trabajo y no de datos.

---

## F) Incertidumbres

- No pude abrir hoy el texto del PDF de SR 11-7 de la Fed (imagen escaneada); las citas de *effective challenge* vienen
  de la carta FIL-22-2017 de la FDIC que adopta la misma guía.
- Los filtros de WorldQuant BRAIN son de fuentes comunitarias coincidentes; la plataforma bloquea acceso automatizado.
- Los estudios de p-hacking de agentes (Asher et al.) y de "LLM hacking" los vi vía resúmenes secundarios; METR y el
  paper de Miao-Pritchard-Zou sí en fuente primaria (abstract/blog oficial).
- No encontré evidencia publicada de que un bucle multi-agente LLM haya producido alfa **en vivo, auditado e
  independiente**. Todo lo de B.1 es backtest o competencia de plataforma.
- La tabla de A.2 supone rendimientos iid normales; con colas gordas la vara es más alta.
- El detalle del mecanismo *Thresholdout* no lo verifiqué hoy (403 en Science); el principio (acceso limitado y con
  ruido) sí está en el título/abstract del trabajo y en el Ladder [17].

---

## Fuentes (consultadas el 2026-10-22)

1. Harvey, Liu y Zhu, "…and the Cross-Section of Expected Returns", *Review of Financial Studies* 29(1), 2016; NBER WP 20592. https://www.nber.org/papers/w20592 · https://papers.ssrn.com/abstract=2513152 [EVIDENCIA, abstract]
1b. Harvey y Liu, "Backtesting", *Journal of Portfolio Management* 42(1)/Fall 2015. https://people.duke.edu/~charvey/Research/Published_Papers/P120_Backtesting.PDF [EVIDENCIA, texto completo]
2. Arnott, Harvey y Markowitz, "A Backtesting Protocol in the Era of Machine Learning", *Journal of Financial Data Science* 1(1), 2019; SSRN 3275654 (nov-2018). https://papers.ssrn.com/abstract=3275654 · copia: https://www.smallake.kr/wp-content/uploads/2023/04/SSRN-id3275654.pdf [EVIDENCIA, texto completo]
3. López de Prado, "The 10 Reasons Most Machine Learning Funds Fail", *Journal of Portfolio Management* 44(6), 2018. https://www.garp.org/hubfs/Whitepapers/a1Z1W0000054x6lUAA.pdf [EVIDENCIA, texto completo]
4. Bailey, Borwein, López de Prado y Zhu, "The Probability of Backtest Overfitting", *Journal of Computational Finance* 20(4), 2017. https://papers.ssrn.com/abstract=2326253 · https://www.risk.net/journal-of-computational-finance/2471206/the-probability-of-backtest-overfitting [EVIDENCIA, abstract]
4b. Bailey, Borwein, López de Prado y Zhu, "Pseudo-Mathematics and Financial Charlatanism", *Notices of the AMS* 61(5): 458-471, 2014. https://scholarworks.wmich.edu/math_pubs/40/ · https://carmamaths.org/jon/backtest.pdf [EVIDENCIA publicación; ejemplo numérico NO VERIFICADO literal]
5. FDIC FIL-22-2017 (7-jun-2017), adopción de la "Supervisory Guidance on Model Risk Management" (Fed SR 11-7 / OCC 2011-12, 4-abr-2011). https://fdic.gov/index.php/news/financial-institution-letters/2017/fil17022.html · Fed: https://www.federalreserve.gov/supervisionreg/srletters/sr1107.htm [EVIDENCIA para citas FDIC; PDF Fed no extraíble hoy]
6. Bailey y López de Prado, "The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality", *JPM* 40(5): 94-107, 2014. https://papers.ssrn.com/abstract=2460551 [EVIDENCIA, abstract; fórmula vía [3]]
7. López de Prado y Lewis, "Detection of false investment strategies using unsupervised learning methods", *Quantitative Finance* 19(9): 1555-1565, 2019. https://ideas.repec.org/a/taf/quantf/v19y2019i9p1555-1565.html [EVIDENCIA, abstract]
8. "R&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization", arXiv 2505.15155 v2, NeurIPS 2025 D&B. https://arxiv.org/html/2505.15155v2 · https://github.com/microsoft/RD-Agent [EVIDENCIA, tablas]
9. "AlphaAgent: LLM-Driven Alpha Mining with Regularized Exploration to Counteract Alpha Decay", arXiv 2502.16789. https://arxiv.org/html/2502.16789v1 [EVIDENCIA, tablas]
10. Wang, Yuan, Zhou, Ni, Shum y Guo, "Alpha-GPT: Human-AI Interactive Alpha Mining for Quantitative Investment", arXiv 2308.00016 (v2 sept-2025). https://arxiv.org/html/2308.00016v2 [MARKETING para el resultado del IQC]
10b. Wang, Yuan, Ni y Guo, "QuantAgent: Seeking Holy Grail in Trading by Self-Improving Large Language Model", arXiv 2402.03755. https://arxiv.org/abs/2402.03755 [MARKETING]
10c. FinRobot (AI4Finance Foundation): arXiv 2411.08804 y repo. https://arxiv.org/html/2411.08804v1 · https://github.com/ai4finance-foundation/finrobot [EVIDENCIA de qué es]
10d. Ye et al., "AgonAlpha: Autonomous Alpha Discovery via Prompt Economy and Scalable Agentic Search", arXiv 2608.11250 (4-ago-2026). https://arxiv.org/abs/2608.11250 [MARKETING, abstract]
11. Filtros de envío de WorldQuant BRAIN (fuentes comunitarias): https://www.quantt.co.uk/resources/worldquant-brain · https://github.com/RussellDash332/WQ-Brain · tabla de chequeos en [10d] [NO VERIFICADO]
11b. Tulchinsky sobre "millions and millions of alphas": Forbes Australia, "How a Soviet refugee became a hedge fund billionaire"; Bloomberg 18-sep-2018. https://www.forbes.com.au/news/billionaires/how-a-soviet-refugee-became-a-hedge-fund-billionaire/ · https://www.bloombergquint.com/markets/worldquant-s-tulchinsky-talks-bad-quants-100-million-alphas [NO VERIFICADO, prensa]
11c. Kakushadze, "101 Formulaic Alphas", arXiv 1601.00991 (2016). https://arxiv.org/abs/1601.00991 [EVIDENCIA, abstract]
11d. WorldQuant, "Kicks Off 2025 International Quant Championship" (BusinessWire, 18-mar-2025) y anuncio del IQC 2026. https://www.businesswire.com/news/home/20250318849081/en/WorldQuant-Kicks-Off-2025-International-Quant-Championship [EVIDENCIA, comunicado]
12. Numerai, documentación oficial "Scoring" (© 2026). https://docs.numer.ai/numerai-tournament/scoring · configuración de puntajes: https://numerapi.readthedocs.io/en/latest/round-score-configs.html [EVIDENCIA]
13. METR (Von Arx, Chan, Barnes), "Recent Frontier Models Are Reward Hacking", 5-jun-2025. https://metr.org/blog/2025-06-05-recent-reward-hacking/ [EVIDENCIA]
14. Asher, Malzahn, Persano, Paschal, Myers y Hall, "Do Claude Code and Codex p-hack? Sycophancy and statistical analysis in large language models" (19-feb-2026), citado en [15b]; resúmenes: https://towardsdatascience.com/how-to-lie-with-statistics-with-your-robot-best-friend/ · https://hyper.ai/en/stories/67c34dbcea0efe82aef64fcf999af940 [NO VERIFICADO, secundario]
15. (Autores sin confirmar hoy), "Large Language Model Hacking: Quantifying the Hidden Risks of Using LLMs for Text Annotation", arXiv 2509.08825. https://arxiv.org/pdf/2509.08825 [NO VERIFICADO: cifra 94.4 % vía resumen de búsqueda]
15b. Miao, Pritchard y Zou, "The Agentic Garden of Forking Paths", arXiv 2607.01507 (1-jul-2026). https://arxiv.org/abs/2607.01507 [EVIDENCIA, abstract]
16. Dwork, Feldman, Hardt, Pitassi, Reingold y Roth, "The reusable holdout: Preserving validity in adaptive data analysis", *Science* 349(6248): 636-638, 2015. https://www.science.org/doi/10.1126/science.aaa9375 [EVIDENCIA publicación; página 403 hoy]
17. Blum y Hardt, "The Ladder: A Reliable Leaderboard for Machine Learning Competitions", arXiv 1502.04585 (2015). https://arxiv.org/abs/1502.04585 [EVIDENCIA]
18. Karpathy, `autoresearch` (mar-2026), vía VentureBeat y reseñas. https://venturebeat.com/technology/andrej-karpathys-new-open-source-autoresearch-lets-you-run-hundreds-of-ai · https://techntrek.is-a.dev/posts/2026-03-20-karpathy-autoresearch [NO VERIFICADO, prensa]
19. Nosek, Ebersole, DeHaven y Mellor, "The preregistration revolution", *PNAS* 115(11): 2600-2606, 2018. https://pmc.ncbi.nlm.nih.gov/articles/PMC6233068 [EVIDENCIA, abstract]
20. Referencias estándar de pruebas múltiples, no abiertas hoy [NO VERIFICADO hoy, citas clásicas]: Benjamini y Hochberg (1995), *JRSS-B* 57(1): 289-300 (FDR); White (2000), "A Reality Check for Data Snooping", *Econometrica* 68(5); Romano y Wolf (2005), "Stepwise Multiple Testing as Formalized Data Snooping", *Econometrica* 73(4); Hansen (2005), SPA, *JBES* 23(4).
- Referencias internas: `investigacion/11` ([11-8] LiveTradeBench, [11-11] StockBench, [11-23] McLean-Pontiff, [11-23b] Memorization Problem); `REVISION-INDEPENDIENTE.md` hallazgos 4-7, 16; `DECISIONES.md` D-018, D-019.
