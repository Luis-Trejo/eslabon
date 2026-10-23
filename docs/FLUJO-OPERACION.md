# Flujo de operación — Eslabón

> Versión 1 · 2026-10-22 · Cómo trabajamos día a día, semana a semana y mes a mes: qué corre solo en la nube, qué
> hace el agente, qué decide Kike y cuándo entra el machine learning. Lámina interactiva para Kike:
> [`laminas/flujo-operacion.html`](laminas/flujo-operacion.html). Este documento es la fuente de verdad para las
> sesiones futuras: si la lámina y este archivo difieren, manda este.

## 1. Cuatro relojes

| Reloj | Quién lo mueve | Para qué |
|---|---|---|
| **Diario** | La nube, sola | Juntar datos, calcular señales, operar en paper, avisar |
| **Semanal** | Kike + agente | La rueda: una pregunta, una prueba honesta, un veredicto, una lección |
| **Mensual** | Agente + consejo de revisión | Revisar el proceso, costos, universo y lecciones; detectar deriva |
| **Trimestral** | Kike decide | Abrir la bóveda de datos frescos (prueba final) y decidir pasos grandes (paper → real) |

## 2. El día (automático; horas ET — CDMX va 2 h antes hasta el 1-nov-2026 y 1 h antes después)

| Hora ET | Qué pasa | Pieza de la arquitectura |
|---|---|---|
| 08:00 / 20:00 CDMX | Archivo de ventas mensuales de Taiwán | Lambda `eslabon-taiwan-archivador` → bronze |
| 09:15 | Arranca la captura intradía (solo si el escenario B sobrevive) | Fargate en horario → DynamoDB |
| 09:30 | Se ejecutan en paper las órdenes preparadas la noche anterior | OMS → adaptador Alpaca paper |
| 10:00 | Conciliación: lo llenado vs lo esperado; alerta si no cuadra | Lambda → DynamoDB / bronze |
| 16:00 | Cierre de mercado | — |
| 18:30-20:40 | Precios del día (Alpaca, Tiingo en tandas) | Lambdas conectores → bronze |
| ~21:00 | Bronze → silver → gold (features, universo point-in-time) | Lambda silver (+ gold) |
| ~21:30 | Estrategias en paper calculan pesos objetivo → **gestor de riesgo** → órdenes para mañana | Lambda de decisión |
| ~21:45 | Estado del día al muro y alertas al correo | `estado` → front / SNS |

Nadie toca nada. Si algo falla, llega alerta a tmle0506@gmail.com y el muro lo marca en rojo.

## 3. La semana: la rueda (Kike + agente)

| Día | Kike | Agente |
|---|---|---|
| **Lunes** | Revisa el muro y su Bitácora; elige **una** pregunta (o aprueba la que propone el agente) | Prepara el **pre-registro**: hipótesis, datos, métrica y criterio para descartarla, antes de ver resultados |
| **Martes-jueves** | Observa el mercado en el muro; anota en la Bitácora lo que le llame la atención | Datos → variables → backtest con costos reales → validación (fuera de muestra, por régimen, N de intentos) |
| **Viernes** | Lee el reporte de una página y **decide**: archivar, iterar o pasar a paper | Reporte + lección en `LECCIONES.md` + intento en el registro de S3 + `PROGRESS.md` |

Reglas: hasta 2 familias por semana, sin tope anual (todo intento cuenta en N; D-029 reemplaza a D-028 y D-019),
máx. 3 estrategias a la vez en paper, ejecución el fin de semana; carril de fuentes en paralelo (D-029); mesa: vigía diario + ronda completa lunes, miércoles y viernes; nada se salta el pre-registro; archivar
también es avance.

## 4. El mes y el trimestre

- **Mensual:** consejo de revisión (Fable u otro modelo, a ciegas) sobre todo el proceso; revisión de gasto vs tope;
  actualización del universo point-in-time; consolidación de lecciones; archivado de `PROGRESS.md`; revisión de
  `PERSISTENCIA.md`.
- **Trimestral:** se sella el trimestre que cerró como **bóveda** (datos que ninguna prueba ha visto). Cada familia
  puede consultarla **una vez** y solo recibe "pasa / no pasa". Kike decide si algo pasa de paper a dinero real
  (fase 4), siempre con su OK en el momento.

## 5. ¿Cuándo entra el machine learning? (compuerta)

El ML **no** es el punto de partida. Entra cuando se cumplen las cuatro:

1. La rueda ya corrió con **reglas simples** sobre datos reales (al menos la estrategia de tendencia C1 y el
   interruptor de burbuja H-IA5 con veredicto).
2. Existen **features en gold** con fecha de disponibilidad (point-in-time) y el universo sin sesgo de selección.
3. Hay una hipótesis **pre-registrada** donde el ML compite contra una **línea base simple** (regla o lineal) con los
   mismos datos.
4. El presupuesto de intentos lo permite (cada entrenamiento cuenta para el Deflated Sharpe).

Cómo se usa la nube cuando entra:

| Herramienta | Para qué | Cuándo |
|---|---|---|
| LightGBM / lineales en **Fargate Spot** | Modelos tabulares sobre features de gold | Al pasar la compuerta |
| **GPU por hora** (EC2 Spot o RunPod, < 10 USD/año previsto) | Clasificar texto con FinBERT, embeddings, modelos fundacionales como línea base | Con noticias/filings o para comparar contra la caminata aleatoria |
| **Bedrock** (Haiku en batch) | Extraer eventos de noticias y reportes hacia el grafo; el tutor del Aula | Etapa 4 (conocimiento) |
| **S3 Vectors** | Buscar "qué se sabía de X el día T" en documentos, decisiones y lecciones | Etapa 4 |
| **Athena** | Consultas ad hoc y lo histórico del muro | Ya |

El ML **solo se queda** si le gana fuera de muestra a la línea base, neto de costos, y sobrevive al paper.

## 6. Quién hace qué

| Actor | Hace | No hace |
|---|---|---|
| **Kike** | Elige preguntas, observa el mercado, anota en la Bitácora, decide veredictos, aprueba gastos, `terraform apply` y cualquier peso real | Programar ni operar a mano |
| **Agente** | Construye, corre la rueda, reporta, mantiene la memoria del proyecto | Dinero real, cambiar `NORTE.md`, gastar sobre el tope, saltarse el pre-registro |
| **Nube** | Corre los relojes diario/intradía sola, guarda todo, avisa | Decidir fuera de las reglas aprobadas |
| **Gestor de riesgo** | Tiene la última palabra antes de cualquier orden | Ceder ante un modelo |

## 7. Cómo se conserva todo (para las sesiones que vienen)

Cada paso deja rastro en su capa (ver `PERSISTENCIA.md`): decisiones → `DECISIONES.md`; lo aprendido →
`LECCIONES.md`; cada corrida → registro de intentos en S3; estado → `PROGRESS.md` y `estado/rebanadas.json`; datos →
bronze/silver/gold. Una sesión nueva arranca con el hook `SessionStart` (3 KB de estado) y este archivo explica el
flujo; no hace falta el chat anterior.
