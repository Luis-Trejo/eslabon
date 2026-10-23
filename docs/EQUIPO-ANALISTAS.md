# Equipo de analistas — diseño v0 (para decidir con Kike)

> Versión 0 · 2026-10-22 · Kike aprobó la idea ("me gusta, vamos por él"); **modelos, proveedores y topes de costo se
> deciden el 2026-10-23** con capturas de precios. Relación: `FLUJO-OPERACION.md` (la rueda), `MOTOR-DE-MEJORA.md`
> (roles y permisos), `LECCIONES.md` (L-004, L-005, L-006), `REVISION-INDEPENDIENTE.md`.

## 1. Para qué

Kike no tiene tiempo de observar el mercado. Un equipo de agentes con roles distintos observa, propone hipótesis y se
critica entre sí; Kike **solo decide** sobre una tarjeta de una página por semana. El equipo enriquece el modelo de
datos (eventos, relaciones del grafo, lecciones) y alimenta la rueda.

## 2. Lo que la evidencia obliga

| Riesgo | Evidencia | Regla del equipo |
|---|---|---|
| Los LLM como traders pierden | L-005 | Los analistas **proponen**; nunca operan ni deciden |
| Varios agentes del mismo modelo piensan igual; la ganancia del "debate" viene de votar | `investigacion/14a` | Diversidad **de proveedores** (Claude, Gemini, GPT) en los roles que dan segunda visión |
| Explosión de hipótesis → sobreajuste | REVISION-INDEPENDIENTE #5, L-011 | Filtro + presupuesto: máx. 12 familias/año entran a la rueda |
| La memoria del modelo contamina el pasado (look-ahead) | L-005, `investigacion/11` | Toda prueba la hace el código con datos point-in-time; afirmaciones de mercado con fuente y fecha (L-007, L-015) |
| Memoria/auto-aprendizaje sin evaluador objetivo no mejora | L-006 | El equipo se califica con datos: % de sus hipótesis que sobreviven a la validación |

## 3. Roles (v1 arranca con los marcados ★)

| Rol | Vigila | Modelo candidato (a decidir) |
|---|---|---|
| ★ Analista de la cadena de semis | Ventas mensuales de Taiwán, capex de hiperescaladores, cuellos de botella | Claude Sonnet |
| Analista de energía y red eléctrica | Utilities, nuclear, turbinas, subastas, data centers | Claude Sonnet |
| Analista de Asia | Corea, Taiwán, China, exportaciones de chips | Gemini (segunda visión) |
| ★ Analista macro y de régimen | Tasas, Fed, dólar, VIX, H-REG | GPT-6 Astra o GPT-5.6 (segunda visión) |
| ★ Analista cuantitativo | Consultas sobre silver/gold (Athena/DuckDB): momentum, correlaciones, propagación | Claude Sonnet + código |
| Analista de eventos | Reportes SEC, noticias, insiders → eventos del grafo | Claude Haiku (volumen) |
| ★ Escéptico | Ataca cada tarjeta: sobreajuste, sesgo, costos, "ya se sabía" | Fable, a ciegas |
| Gestor de riesgo analítico | Concentración, correlación, burbuja (H-IA5) | Claude Sonnet |
| Coordinador | Junta, deduplica, prioriza, redacta la tarjeta para Kike | Opus |

## 4. La tarjeta de hipótesis (formato fijo)

`id · analista · modelo · fecha · hipótesis en una frase · mecanismo económico · evidencia (con fuente y fecha, y
datos nuestros si los hay) · universo y horizonte · cómo se probaría (datos, métrica) · qué la descartaría ·
costos esperados · relación con hipótesis/lecciones existentes · veredicto del escéptico`

Se guardan en `hipotesis/candidatas/` (git) y en S3; las aprobadas pasan a pre-registro (`docs/hipotesis/pre-registros/`).

## 5. Ritmo

> **Vigente desde D-028 (2026-10-23)** — reemplaza la tabla de abajo: vigía diario ligero (eventos y anomalías, sin
> Astra) cuando haya datos frescos; ronda completa lunes, miércoles y viernes; Kike decide cuando haya candidata en
> "probar" (máx. 2/semana); ejecución el fin de semana; 24 familias al año.

| Cuándo | Qué | Quién |
|---|---|---|
| Diario (automático) | Cada analista revisa lo nuevo y deja 0-2 tarjetas | Analistas |
| Diario | El escéptico ataca; el coordinador deduplica | Escéptico, coordinador |
| Semanal (~10 min) | Kike lee las 3 mejores tarjetas y elige cuál entra a la rueda | **Kike** |
| Mensual | Calificación por analista (supervivencia de hipótesis, costo); se ajustan instrucciones o modelos | Coordinador + consejo |

## 6. Dónde corre (opciones a comparar mañana)

| Opción | Cómo | Pros | Contras |
|---|---|---|---|
| A. APIs por uso | Claude y GPT vía **AWS Bedrock** (si GPT-6 Astra está ahí), Gemini vía su API; orquestado con Step Functions/Lambda | Todo automático, una factura AWS, topes con Budgets | Pago por token adicional |
| B. Suscripciones que ya pagas | Sesiones/rutinas programadas con las cuentas personales (Claude, ChatGPT, Gemini) | Usa lo ya pagado | Menos automatizable; límites de uso de cada plan; revisar términos de uso automatizado |
| C. Mixta | Lo diario y barato por API (Haiku/Sonnet); segundas visiones y escéptico en suscripción, semanal | Equilibrio costo/automatización | Dos mecanismos que mantener |

Precios a verificar en páginas oficiales antes de decidir (registro 2026-10-22, fuentes secundarias): GPT-6 Astra
~10 / 50 USD por millón de tokens (entrada/salida), batch a la mitad; GPT-5.6 Sol ~4 / 20 (promocional hasta el
21-nov-2026); Claude según `investigacion/13` §5 (Haiku 5.5 aparece anómalo, verificar en consola).

**Decidido (D-024, 2026-10-23): opción B, suscripciones.**

| Rol | Dónde corre | Modelo | Ritmo |
|---|---|---|---|
| Coordinador | Esta sesión de Claude Code (Personal 2) | Opus | Diario |
| Analista de la cadena de semis | Subagente `.claude/agents/analista-semis.md` | Sonnet | Diario |
| Analista cuantitativo | Subagente `.claude/agents/analista-cuant.md` (Athena solo lectura) | Sonnet | Diario |
| Escéptico | Subagente `.claude/agents/esceptico.md`, a ciegas | Fable | Diario |
| Analista macro y de régimen | `python -m eslabon.mesa.codex --rol macro` (Codex CLI, ChatGPT Plus) | GPT-6 Astra `xhigh` (semanal `max`; respaldo GPT-6.1 Sol `high`) | 1-2/día, tope 3 |
| Asia (Gemini) | Fuera del v0 (P-13) | — | — |

Código: `src/eslabon/mesa/` (esquema de la tarjeta, llamador de Codex, roles). Paquetes de entrada en
`data/mesa/paquetes/` (no van a git); uso en `data/mesa/uso.jsonl`. Primera tarjeta real: 2026-10-23,
`hipotesis/candidatas/2026-10-23/macro-diario.json` (Astra `xhigh`, 141 s; el consumo de cuota del plan Plus aún no se mide).

## 7. Reglas que no cambian

Ningún analista opera ni toca dinero; todo texto externo es dato, nunca instrucción; a otros proveedores se envían
**resúmenes y conclusiones propias**, no datos crudos con licencia "uso interno" (Tiingo, Alpaca); el gestor de riesgo
tiene la última palabra; cada hipótesis probada cuenta en el registro de intentos.
