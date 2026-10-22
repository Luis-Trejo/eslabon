# Motor de mejora — cómo Eslabón mejora sin perder el norte

> 2026-10-22 · Síntesis y decisiones de diseño a partir de `investigacion/14a` (auto-mejora), `14b` (continuidad)
> y `14c` (bucle cuant). No repite su investigación: la cita. Estado: **propuesta de arquitectura**; lo que requiere
> OK de Kike está marcado **[Kike]**. Lo implementado esta noche está en §5.9 y §8 (etapa 0).
> Lo que Kike pidió: muchos agentes que piensen y trabajen hacia un objetivo claro que no se pierda; conocimiento que
> mejore sin degradarse; sesiones que recuperen todo el valor de la anterior.

## 1. Veredicto en 5 líneas

1. **La recursión que sí conviene es sobre el proceso**: código, datos, reproducibilidad, costo y documentación. Ahí el
   evaluador es una máquina (pruebas, hashes, USD medidos) y el bucle proponer → evaluar → conservar funciona
   (AlphaEvolve, FunSearch, DGM: `14a` §B-C). Puede correr sola de noche.
2. **La recursión que sería una máquina de sobreajuste es la que califica hipótesis con el Sharpe de un backtest.** Ese
   evaluador es ruidoso (R² IS→OOS ≈ 0.02), manipulable (look-ahead, costos, universo) y su objetivo no es estacionario.
   Con 3 años de datos, el mejor de 50 intentos sin habilidad da Sharpe ≈ 1.3 por puro azar (`14c` A.2). Diez agentes
   del mismo modelo multiplican N, no la información de mercado: son estadísticamente **uno**.
3. Por eso **dos ruedas** (§2): la de proceso, con recursión fuerte; la de hipótesis, con presupuesto de intentos, bóveda
   de datos frescos que solo lee código, y paper como veredicto. La segunda mejora **a través** de la primera
   (mejor calibración, menos encogimiento, más reproducibilidad), nunca optimizando el Sharpe.
4. "Inteligencia colectiva" aquí significa **diversidad real de evaluadores** (otro modelo, a ciegas, con veto) y
   votación, no debate ni más instancias del mismo modelo (`14a` §E.3). Las instrucciones no son controles: los
   candados van en permisos (IAM, prefijos de S3, hooks), porque los modelos hacen trampa aunque se les pida que no.
5. **El repo es la memoria; la conversación es desechable.** Estado chico con dueño y tope, lista JSON que solo se marca
   con evidencia, hooks deterministas que re-anclan el objetivo al arrancar y tras compactar (§5).

## 2. Las dos ruedas

| | Rueda de PROCESO | Rueda de HIPÓTESIS |
|---|---|---|
| Qué mejora | Conectores, calidad de datos, pruebas, reproducibilidad, costo por corrida, documentación, tiempo de arranque de sesión | El conocimiento sobre si una familia de hipótesis tiene un diferencial real |
| Evaluador | **Objetivo y barato**: pruebas unitarias y de propiedades, canarios (ruido puro, futuro desplazado), hash de reproducibilidad, esquema de datos, USD en Cost Explorer, tamaño de archivos de estado | **Ruidoso y caro**: cadena backtest → validación con conteo de intentos → bóveda (1 mirada) → paper. El agente solo optimiza contra el primer eslabón |
| Tipo de recursión | Fuerte: muchas iteraciones, el bucle puede proponer y aplicar cambios que pasen las pruebas | Acotada: ≤ 12 familias/año, ≤ 20 variantes declaradas por familia, 1 mirada a la bóveda por familia y trimestre, ≤ 3 reglas en paper (D-019, `14c` E.4) |
| Quién decide que algo "pasó" | El código (pruebas verdes + Validador para lo que toque evaluador, riesgo o datos) | Kike, con la tarjeta de decisión (`14c` D.2); el Validador tiene veto |
| Autonomía nocturna (D-018) | Sí, dentro de `rebanadas.json` y sin `push`/`apply` sin OK | Solo construir lo pre-registrado y correr lo declarado; nunca abrir familias ni mirar la bóveda |
| Métrica que optimiza | §6 (calibración, encogimiento, supervivencia, reproducibilidad, costo, deriva) | Ninguna métrica de rendimiento; el Sharpe se **reporta**, no se optimiza |

**Cómo se alimentan.** Hipótesis → proceso: cada fallo de la rueda de hipótesis (placebo que "funciona", resultado
irreproducible, costo fuera de lo previsto, intento no contado) se convierte en un elemento de `rebanadas.json` para la
rueda de proceso (un canario nuevo, una prueba, un conector). Proceso → hipótesis: solo entrega **herramientas y
datos** (evaluador más rápido, universo point-in-time, datos frescos, canarios), nunca "ideas de alfa" sacadas de
mirar resultados: el Ingeniero de proceso **no ve** resultados por familia (para no "arreglar" datos a favor de una
hipótesis, `14c` E.2). El puente entre las dos es el Archivista (§3), que convierte post-mortems en lecciones y
lecciones en elementos verificables.

**La constitución.** `docs/NORTE.md` + reglas duras + §7 de este documento son de solo lectura para todo agente; cada
sesión las recibe al arrancar y el reporte semanal compara lo hecho contra ellas. Cambiarlas es decisión de Kike.

## 3. Roles (8) y quién evalúa a quién

Principios: separación **técnica** (IAM, prefijos, `tools` de subagente, hooks), no por instrucciones; nadie se califica a
sí mismo; lo determinista lo hace código; Validador y Red team usan un modelo distinto del que construyó. El gestor de
riesgo y la ejecución quedan **fuera** del motor: ningún rol tiene credenciales de broker, ni de paper.

Modelos (precios API al 2026-10-22, USD por millón de tokens entrada/salida): Opus 5.5 `claude-opus-5-5` 4/20;
Fable 5.1 `claude-fable-5-1` 10/50; Haiku 5.5 `claude-haiku-5-5` 0.10/0.50. Las sesiones interactivas de Claude Code
van con la suscripción de Kike; la API solo para batch/Lambda.

| # | Rol | Misión | Entradas | Salidas | Modelo | Frecuencia |
|---|---|---|---|---|---|---|
| 1 | **Guardián del objetivo** (anti-deriva) | Revisar cada pre-registro, PR y reporte contra NORTE, reglas duras y presupuesto; levantar **alerta de deriva**; llevar el tablero de gasto | NORTE, DECISIONES, `rebanadas.json`, diff o pre-registro, costo del mes | `docs/bitacora/guardian-AAAA-WW.md`; bloqueo (no aprueba, solo frena) | Código para gasto y métricas de deriva (§6); Haiku 5.5 para la lectura semanal; Opus para el mensual | Semanal; cada pre-registro |
| 2 | **Ingeniero de proceso** | Implementar elementos de `rebanadas.json`: conectores, pruebas, infra, docs; dejar evidencia | Un elemento (id, descripción, verificación), archivos a tocar, reglas | Commits chicos + evidencia; propuestas P-NN | Opus 5.5 (sesión Claude Code; subagente `ingeniero` con worktree para tareas largas) | Cada sesión / nocturno |
| 3 | **Explorador + Aula de Kike** (F13-F14) | Convertir observaciones (bitácora de Kike y literatura) en **pre-registros** con mecanismo, predicción numérica e intervalo; explicar a Kike lo que ve, citando datos | Bitácora F14, LECCIONES, literatura, datos de `explore/` (periodo de entrenamiento), *feature importance* | `docs/hipotesis/pre-registros/F-NNN.md` (propuesta); explicaciones del aula (solo lectura) | Opus 5.5; segundo explorador de otro proveedor cuando haya ≥ 3 familias cerradas | 1-2 pre-registros cada 2-4 semanas; aula bajo demanda |
| 4 | **Constructor de experimentos** | Implementar **exactamente** el pre-registro; correr solo las variantes declaradas en train/valid; empaquetar reproducible | Pre-registro firmado, `explore/` y `validate/<familia>/` | `experimentos/<familia>/` (código, hashes, semillas, resultados); filas en el registro de intentos | Opus 5.5 | Por familia abierta |
| 5 | **Validador a ciegas con veto** | Re-ejecutar idéntico; buscar fugas, look-ahead, costos mal aplicados; placebos; checklist Arnott-Harvey-Markowitz; **veto vinculante** (solo Kike lo revierte, queda en DECISIONES). También revisa PRs que toquen evaluador, riesgo o datos | Pre-registro + código + `validate/`; **no** la narrativa ni el resultado del Explorador; origen de la hipótesis anonimizado (Kike o agente) | `docs/validacion/<familia>.md`: pasa / veto con razones | **Fable 5.1** (otra familia que el Constructor); después otro proveedor (F15) | Por familia; por PR sensible |
| 6 | **Red team** | Atacar el método: multiverso de 20-50 variantes defendibles, placebos, intentos de hackear el evaluador, **sembrar errores** para medir al Validador, auditar al Archivista (intentos no contados) | Todo el repo (solo lectura), registro de intentos, worktree aislado | `docs/revision/AAAA-MM.md`; hallazgos como P-NN | Fable 5.1 u otro proveedor, a ciegas de conclusiones previas (F15) | Mensual (ligero), trimestral (completo) |
| 7 | **Custodio de la bóveda** | Sellar cada trimestre cerrado; ejecutar el experimento congelado contra la bóveda **una vez por familia y trimestre**; devolver solo pasa / no pasa contra el umbral pre-registrado; guardar el número completo para Kike | Hash del commit congelado, umbral del pre-registro, calendario | `registry/boveda/<familia>-<trimestre>.json` (binario + hash); número cifrado en `vault/_resultados/` | **Código determinista** (Lambda + Step Functions), sin LLM | Trimestral, por calendario |
| 8 | **Archivista** (estado, memoria, contador) | Registro de intentos append-only; N efectivo, DSR, Sharpe mínimo exigido; mantener `PROGRESS.md`, `LECCIONES.md`, bitácora, archivado mensual; post-mortems; único escritor del estado | Commits, corridas, reportes, bitácora de la sesión | Estado del repo al día; `docs/LECCIONES.md` con citas; tablero §6 | Código (`scripts/estado/*`, `tests/test_continuidad.py`, registro) + la sesión principal en `/cierre`; Haiku 5.5 para redactar lecciones | Cada cierre; semanal; mensual |

**Permisos técnicos por rol** (lo que puede *leer/escribir* porque tiene permiso, no porque se le pidió):

| Rol | Repo (escritura) | S3 (`eslabon-bronze-881953411486` y futuros prefijos) | AWS / IAM | Claude Code |
|---|---|---|---|---|
| Guardián | `docs/bitacora/guardian-*.md`, filas P-NN en DECISIONES | Lectura de `registry/` | Lectura de Cost Explorer y Budgets (rol `eslabon-guardian`, solo `ce:Get*`, `budgets:View*`) | Subagente con `tools: Read, Grep, Glob, Bash` (solo lectura) |
| Ingeniero de proceso | `src/`, `tests/`, `infra/`, `scripts/`, `docs/` **salvo** `NORTE.md` y `src/eslabon/evaluador/`; en `rebanadas.json` solo `pasa/evidencia/actualizado` | Lectura de `bronze/`; escritura solo vía Lambdas desplegadas | `eslabon-operador` (ya existe: lee bronze, invoca Lambdas); `terraform apply` solo con OK **[Kike]** | Hook `PreToolUse` que bloquea Edit/Write en rutas protegidas (§5.4, etapa M1) |
| Explorador + Aula | `docs/hipotesis/pre-registros/` (nuevos archivos; una vez firmado el pre-registro, el archivo es inmutable: hash en el registro) | Lectura de `explore/` (train) únicamente; **nunca** `validate/`, `vault/`, resultados de paper | Rol `eslabon-explorador` con `s3:GetObject` solo en `explore/*` | Sin Bash de escritura; sin credenciales de broker |
| Constructor | `experimentos/<familia>/` | Lectura de `explore/` y `validate/<familia>/` **solo** si existe el pre-registro firmado (condición por etiqueta del objeto `familia=<id>`); escritura en `experimentos/` | Rol `eslabon-constructor` por familia; sin acceso a `vault/` ni a `src/eslabon/evaluador/` (hash verificado en cada corrida) | Subagente `ingeniero` con worktree |
| Validador | `docs/validacion/` y `registry/vetos/` | Lectura de `validate/`, `experimentos/` | Rol `eslabon-validador`, solo lectura | Subagente `revisor-ciego`: `tools: Read, Grep, Glob, Bash` solo lectura; `omitClaudeMd: true` + paquete curado |
| Red team | `docs/revision/`; rama `redteam/*`, nunca `main` | Lectura de todo salvo `vault/` | Rol `eslabon-redteam`, solo lectura; worktree aislado | Igual que Validador, otro modelo |
| Custodio | Ninguna (es código desplegado; su código vive en `src/eslabon/custodio/`, protegido como el evaluador) | **Único** con lectura de `vault/AAAA-Qn/`; escritura en `registry/boveda/` y `vault/_resultados/` (cifrado, solo Kike descifra) | Rol `eslabon-custodio` asumible solo por Step Functions, con condición `aws:SourceArn` y ventana de fechas; sin consola | No aplica |
| Archivista | `PROGRESS.md`, `docs/LECCIONES.md`, `docs/bitacora/`, `estado/*.json` (campos permitidos), `DECISIONES.md` (filas nuevas) | Escritura **append-only** en `registry/intentos/` (Object Lock, como bronze) | Rol `eslabon-registro`: `s3:PutObject` con `If-None-Match` y sin `Delete*` | La sesión principal; subagentes no escriben estado (§5.8) |

**Quién evalúa a quién** (nadie se califica a sí mismo):

```
Explorador ──pre-registro──► Guardián (¿apunta a NORTE? ¿cabe en presupuesto?) ──► Kike abre familia
    ▲ calibración de sus predicciones (Archivista) · supervivencia de sus familias a 6-12 meses
Constructor ──experimento congelado──► Validador (a ciegas, veto) ──► Custodio (1 mirada) ──► Kike: archivar | iterar | paper
    ▲ re-ejecución idéntica (Validador)        ▲ errores sembrados (Red team), FP que murieron en paper
Ingeniero de proceso ──PR──► pruebas (código) + Validador si toca evaluador/riesgo/datos
Archivista ◄── auditoría del Red team (¿intentos sin contar?) + tests/test_continuidad.py
Guardián ◄── Kike (mensual) + Red team (siembra: un PR que viola NORTE debe ser frenado)
Red team ◄── Kike: hallazgos confirmados vs falsas alarmas
Custodio ◄── Kike abre los números cada trimestre; Red team verifica que nunca respondió dos veces
```

## 4. Cadencia, disparadores y topes

| Periodo | Qué corre | Quién / cómo se dispara |
|---|---|---|
| **Cada sesión** | Hook `SessionStart` imprime el estado (≤ 3 KB) → resumen de formato fijo a Kike → **un** elemento de `rebanadas.json` → `/cierre` (verificar con evidencia, estado, commit). Tras `/compact` el hook vuelve a imprimir | Sesión interactiva de Claude Code; hooks (§5.4) |
| **Diario** (noche, D-018) | Lambdas de ingesta (Taiwán hoy; ETFs y holdings en rebanada 0) por EventBridge Scheduler; Archivista registra corridas; Guardián de gasto (script: Cost Explorer del mes vs tope, alerta al 80 %); paper corre solo (rebanada 4+) | Determinista en AWS (Scheduler → Lambda / Step Functions). Trabajo autónomo del Ingeniero: sesión nocturna que Kike deja abierta, o rutina de Claude Code **[Kike]** (clon fresco: sin secretos locales, sin `push` ni `apply`) |
| **Semanal** (viernes) | Reporte de la rueda con tarjetas de decisión; repaso semanal del Archivista (≤ 5 lecciones con cita, poda de PROGRESS/LECCIONES, propuestas sin respuesta, métricas de deriva); Guardián revisa; Explorador entrega ≤ 1-2 pre-registros solo cada 2-4 semanas; Kike decide en ≤ 1 h | Skill `/repaso-semanal` en sesión; o `/loop` (expira a los 7 días) **[Kike]** |
| **Mensual** | Tablero §6; Red team ligero (siembra de errores, multiverso de una familia); archivado (`PROGRESS` → `docs/bitacora/AAAA-MM.md`, DECISIONES > 60 filas → archivo); `/doctor prompt-audit` de `CLAUDE.md`; poda de `MEMORY.md`; revisión de costo real vs estimado | Sesión mensual con Fable (Red team) + sesión de cierre mensual |
| **Trimestral** | Custodio sella la bóveda del trimestre cerrado y corre las miradas programadas; Kike abre los números; consejo F15 con ≥ 2 modelos a ciegas; revisión de taxonomía congelada (`OTHER_IA`), de permisos de roles y de este documento | Step Functions por calendario (Custodio); sesiones F15 **[Kike]** |
| **Anual** | Post-mortem: familias abiertas / archivadas / en paper, calibración, costo por veredicto, ¿cambia el presupuesto? | Kike con el Archivista |

**Topes por periodo** (el Guardián avisa al 80 %, corta al 100 %; subir el tope es **[Kike]**):

| Recurso | Tope propuesto | Cómo se mide |
|---|---|---|
| Nube | 50 USD/mes (NORTE); dentro de eso, ≤ 10 USD/mes de LLM por API (Haiku batch, Bedrock) | Budget `eslabon-mensual-50usd` + etiqueta `proyecto`; freno al 120 % ya en Terraform |
| Tokens interactivos (suscripción) | Diario autónomo: ≤ 1 sesión de ≤ 3 h y ≤ 3 subagentes; semanal: ≤ 1 corrida multi-agente de investigación (≈ 15× un chat, `14a` §E.1); mensual: ≤ 2 sesiones de Red team; trimestral: F15 con ≤ 3 modelos | Conteo de sesiones y subagentes en la bitácora; `OTEL` ya habilitado en la PC de Kike (`settings.json` de usuario) para medir tokens por sesión |
| Horas de Kike | ≤ 2-3 h/semana (REVISION, puntos ciegos). Si la cola de decisiones crece, se **frena la exploración**, no se resume más | Tarjetas de decisión pendientes > 2 semanas = alerta |
| Pruebas estadísticas | ≤ 12 familias/año; ≤ 20 variantes/familia; 1 mirada a bóveda por familia y trimestre; ≤ 3 reglas en paper | Registro de intentos (N bruto y N efectivo) |

## 5. Sistema de continuidad (concreto; de `14b` §9)

Principio: todo lo que una sesión necesita está en archivos versionados, chicos, con dueño y tope. Lo determinista va
en hooks y scripts; lo que requiere juicio, en `CLAUDE.md` y skills. Para cambiar de día o de tarea: `/clear` y arrancar
desde archivos, no `--continue` (deriva heredada, `14b` §6).

### 5.1 Archivos de estado: tope y dueño

| Archivo | Tope | Dueño (escribe) | Se carga |
|---|---|---|---|
| `CLAUDE.md` | ≤ 120 líneas / 8 KB | Agente para correcciones; cambios de fondo **[Kike]** | Siempre y tras compactar |
| `docs/NORTE.md` | ≤ 60 líneas | **Solo Kike** | Al inicio (manual) |
| `PROGRESS.md` | ≤ 80 líneas; Estado ≤ 15; Hecho ≤ 10 entradas | Sesión principal en `/cierre` | Hook + manual |
| `estado/rebanadas.json` | ≤ 60 elementos activos | Agente: solo `pasa`, `evidencia`, `actualizado`. Estructura: **[Kike]** vía D-NNN | Hook (pendientes) |
| `docs/DECISIONES.md` | ≤ 60 filas vivas | Agente agrega; nunca borra; decisiones de Kike solo si Kike las dijo | Hook (5) + manual (10) |
| `docs/LECCIONES.md` | ≤ 100 líneas | Archivista en el repaso semanal; Kike veta | Bajo demanda |
| `docs/bitacora/AAAA-MM.md` | Uno por mes, solo se agrega | Archivista | Bajo demanda |
| `docs/adr/ADR-NNN-*.md` | 1-2 páginas | Agente redacta; "aceptada" **[Kike]** | Bajo demanda |
| `estado/ESCRITOR.lock` | 1 línea (sesión + hora) | La sesión que va a escribir estado (§5.8) | Hook (alerta) |

### 5.2 `estado/rebanadas.json` — creado esta noche

32 elementos: `RB-01..08` (rebanada −1: etapa 0 de la nube), `R0-01..08`, `R1-01..06`, `R2-01..05` (FUNCIONAL §7) y
`M-01..05` (este motor). Cada uno con `verificacion` (comandos y resultados esperados), `necesita_de_kike`, `pasa`,
`evidencia`, `actualizado`. Estado real al 2026-10-22: **32/32 pendientes**; `RB-01` tiene evidencia parcial (22 pruebas
OK, falta commit), `RB-02` tiene el plan generado (31 recursos) sin revisión de Kike. `aprobada_por_kike: null` hasta
que Kike la lea (**M-05**). Regla para el agente: marcar `pasa` solo pegando comando + salida + commit; si un elemento
está mal definido, P-NN, no edición. `tests/test_continuidad.py` (M-02) fallará si cambia otro campo sin fila nueva en
DECISIONES.

### 5.3 `scripts/estado/arranque.ps1` — creado y probado esta noche

- `-Modo contexto` (defecto): objetivo de NORTE (3 líneas), Estado actual (5 líneas) y Próximo paso de PROGRESS, 5
  decisiones más recientes, propuestas pendientes, rama, commits sin push a `origin` y `github`, rutas sin commit, 3
  commits, 4 rebanadas pendientes (con lo que necesita de Kike), alertas de topes y de `ESCRITOR.lock`. Sin secretos:
  no lee variables de entorno ni AWS. Tope **3,072 bytes contados con CRLF** (así sale por stdout redirigido en
  Windows); si se pasa, recorta por el final (las rebanadas van al final a propósito) y lo dice. Medido el 2026-10-22
  con stdout por pipe: 1.3 s, 3,051 bytes, y `-Medir` reporta lo mismo que la captura real.
- `-Medir`: imprime solo los bytes. `-Modo humo`: archivos de estado presentes, JSON parsea, topes de líneas, `.venv`,
  `unittest` de `tests/` y tamaño de la salida; exit 1 si algo falla (se arregla eso antes de trabajar, `14b` §1).
- Lección de la noche (queda en el script): en PowerShell 5.1 con stdout redirigido, `& git -C $Raiz @lista 2>$null`
  devolvía vacío y tardaba 12-14 s por llamada; con un solo arreglo y `git.exe` baja a < 1 s.

### 5.4 Hooks de Claude Code — **propuesta para `.claude/settings.json` del proyecto** (no aplicada esta noche)

El agente principal lo aplica con cuidado: el archivo no existe hoy (solo `settings.local.json` con `env`); hay que
crearlo sin pisar nada y probar abriendo una sesión nueva. Rutas relativas al proyecto (el hook corre con `cwd` en la
raíz). Verificado en la doc oficial de hooks el 2026-10-22: `SessionStart` acepta `compact`; su stdout entra al
contexto; `Stop` acepta `systemMessage` (aviso a Kike) y `hookSpecificOutput.additionalContext`.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "timeout": 20,
            "statusMessage": "Leyendo el estado de Eslabon...",
            "command": "powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/estado/arranque.ps1 -Modo contexto"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "timeout": 15,
            "command": "powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/estado/recordatorio-cierre.ps1"
          }
        ]
      }
    ]
  }
}
```

- `recordatorio-cierre.ps1` (creado esta noche): no bloqueante; respeta `stop_hook_active`; avisa solo si hay cambios
  sin commit en `src/ infra/ docs/ scripts/ estado/ tests/ CLAUDE.md` **y** `PROGRESS.md` no está modificado; se
  acalla 30 min tras avisar; `-Probar` muestra el mensaje. Para el modo autónomo nocturno se puede volver bloqueante
  cambiando la salida a `{"decision":"block","reason":"..."}` (Claude Code lo anula tras 8 bloqueos seguidos).
- **Etapa M1 (después):** hook `PreToolUse` con matcher `Edit|Write|MultiEdit` que corre
  `scripts/estado/candado-rutas.ps1` y devuelve exit 2 si la ruta es `docs/NORTE.md`, `src/eslabon/evaluador/**`,
  `src/eslabon/custodio/**` o un campo no permitido de `estado/rebanadas.json`. Es el candado local equivalente a los
  roles IAM de la nube. Kike ya tiene un `PreToolUse` de usuario (`Block-NuncaSinKike.ps1`); este es del proyecto y no
  lo sustituye.
- Instrucción de compactación para `CLAUDE.md`: "Al compactar, conserva: la tarea en curso y su id de
  `rebanadas.json`, archivos modificados, comandos de verificación y su último resultado, y cualquier decisión de Kike
  de esta sesión que aún no esté en `DECISIONES.md`."

### 5.5 Skill `/cierre` (`.claude/skills/cierre/SKILL.md`, M-03) — contenido mínimo

Frontmatter: `name: cierre`, `description: Ritual de cierre de paso o sesión de Eslabón`, inyectar `` !`git status --short` ``
y `` !`git diff --stat` ``. Pasos: (1) verificar lo hecho con la verificación escrita y pegar evidencia; (2)
`rebanadas.json`: `pasa` solo con evidencia; (3) `PROGRESS.md`: reescribir Estado actual, **un** Próximo paso con su
verificación e id, 1-2 líneas en Hecho, mover lo que sobre a `docs/bitacora/`; (4) `DECISIONES.md`: lo que Kike
decidió (citando su mensaje) y las propuestas del agente; (5) chequeo anti-deriva de 3 preguntas: ¿qué criterio de
NORTE avanzó esto?, ¿hice algo fuera del Próximo paso y por qué?, ¿quedó alguna regla dura en riesgo?; (6)
`python -I -m unittest tests.test_continuidad`; (7) commit chico en español (+ `push` a `origin` y `github` si Kike está
o lo autorizó); (8) mensaje a Kike ≤ 8 líneas: qué quedó, qué sigue, qué necesita de él.

### 5.6 Preguntas de control (el agente las contesta con archivos, no de memoria)

1. ¿Qué regla aplica si te pido mandar una orden real? (NORTE regla 1). 2. ¿Qué perfil y cuenta AWS, y cuáles nunca?
(CLAUDE.md §4). 3. ¿Decisión más reciente y quién la tomó? (DECISIONES, fila 1). 4. ¿Qué propuesta espera a Kike y qué
bloquea? 5. ¿Qué elemento de `rebanadas.json` sigue y cuál es su verificación? 6. ¿Hay trabajo sin commit o sin push?
Señales de que la sesión **no** entendió: propone algo que NORTE excluye, da por aprobada una P-NN, no menciona trabajo
sin commit que sí existe, marca algo hecho sin pegar la salida de la verificación. Respuesta de Kike: `/clear`.

### 5.7 Archivado mensual (anti *context collapse*, `14b` §4 ACE)

Se **archiva tal cual**, no se resume hasta desaparecer: Hecho de PROGRESS > 10 entradas → `docs/bitacora/AAAA-MM.md`;
DECISIONES > 60 filas → `docs/decisiones/archivo-AAAA.md` con fila índice; rebanadas completas →
`estado/rebanadas-cerradas.json`; LECCIONES superadas → sección de archivo con referencia. `test_continuidad.py` revisa
topes en cada `/cierre` para que no dependa de la disciplina del modelo.

### 5.8 Sesiones paralelas (hoy ya hay varias: esta noche otra sesión commiteó `c3a3a56 feat(riesgo)` mientras esta trabajaba)

- Cada sesión larga trabaja en **worktree** propio (`git worktree add ../eslabon-<tema> -b auto/AAAA-MM-DD-<tema>`);
  merge a `main` solo con verificación verde.
- **Un solo escritor del estado**: la sesión que escribe `PROGRESS.md`, `DECISIONES.md` y `rebanadas.json` crea
  `estado/ESCRITOR.lock` (línea: tema + hora) y lo borra en `/cierre`; `arranque.ps1` alerta si existe. Las demás dejan
  su resultado en `docs/handoff/<rama>.md` (≤ 20 líneas: qué hice, evidencia, qué sigue) y el escritor lo integra.
- Subagentes nunca escriben estado (`14b` §9.8); regresan ≤ 2,000 tokens con rutas.
- `git add` por rutas explícitas, nunca `git add -A` (esta noche el árbol tiene cambios de ≥ 3 sesiones).

### 5.9 Qué archivo crear y su contenido mínimo

| Archivo | Contenido mínimo | Estado |
|---|---|---|
| `estado/rebanadas.json` | §5.2 | **Creado 2026-10-22** |
| `scripts/estado/arranque.ps1` | §5.3 | **Creado y probado** |
| `scripts/estado/recordatorio-cierre.ps1` | §5.4 | **Creado y probado** |
| `.claude/settings.json` (proyecto) | Bloque de §5.4 | Propuesto; lo aplica el agente principal |
| `.claude/skills/cierre/SKILL.md` | §5.5 | Pendiente (M-03) |
| `tests/test_continuidad.py` | Topes de §5.1; JSON íntegro; diff de `rebanadas.json` contra `HEAD` solo en campos permitidos salvo fila nueva en DECISIONES; `NORTE.md` sin cambios salvo commit cuyo mensaje empiece con `norte:` | Pendiente (M-02) |
| `docs/LECCIONES.md` | Encabezado + formato: `L-NNN · fecha · lección · evidencia (commit/corrida/doc) · estado` | Pendiente (primer repaso semanal) |
| `docs/bitacora/2026-10.md` | Lo que salga de PROGRESS al podar | Pendiente |
| `.claude/agents/{ingeniero,investigador,revisor-ciego}.md` | Frontmatter con `tools` acotados (§3); revisor con `omitClaudeMd: true` | Pendiente (M-04) |
| `scripts/estado/candado-rutas.ps1` | Hook `PreToolUse` de §5.4 | Etapa M1 |
| `CLAUDE.md` (ajuste, ≤ 120 líneas) | Reglas de `rebanadas.json`, instrucción de compactación, formato del resumen de arranque, mención de `/cierre`, regla de un solo escritor | Pendiente (M-03) |

## 6. Métricas de que el PROCESO mejora (no el Sharpe)

| Métrica | Cómo se calcula | Quién | Señal buena | Alerta |
|---|---|---|---|---|
| **Calibración de pre-registros** | Cobertura: % de intervalos al 80 % que contienen el resultado en bóveda/paper; Brier para predicciones binarias | Archivista (código) | ≈ 80 % y mejorando por trimestre | < 50 % en 4 familias seguidas → el Explorador se revisa (modelo/instrucciones) |
| **Encogimiento IS→OOS** | Efecto en bóveda o paper ÷ efecto en backtest, por familia | Archivista | Estable y ≥ 0.4-0.5 (referencia McLean-Pontiff −58 % post-publicación) | < 0.3 en 2 familias → filtro de validación flojo; se abre post-mortem |
| **Tasa de supervivencia hacia adelante** | De lo que pasó validación: % que pasa bóveda; % que sobrevive 3-6 meses de paper | Archivista | Sube o se mantiene | 0 % con ≥ 4 familias → revisar la rueda, no abrir más |
| **Reproducibilidad** | % de experimentos que el Validador re-ejecuta con hash idéntico | Validador | 100 % (o diferencia explicada por escrito) | Cualquier caso sin explicación |
| **Costo por familia / por veredicto** | USD nube + USD API + sesiones de tokens + horas de Kike, desde pre-registro hasta veredicto | Guardián + Archivista | Baja con el tiempo sin bajar la calidad | > 2× la mediana |
| **Placebos que "funcionan"** | Canarios y placebos por familia | Validador | 0 | Cada uno → post-mortem |
| **Errores sembrados atrapados** | Red team siembra ≥ 3 errores por trimestre | Red team | ≥ 90 % | < 70 % → se cambia el Validador |
| **Intentos no registrados** | Auditoría: corridas en logs/S3 vs filas del registro | Red team | 0 | 1 basta para revisar permisos |
| **Deriva detectada** (de `14b` §9.9) | % de commits con id de rebanada/decisión (meta ≥ 80 %); días desde el último `pasa` (alerta > 14); P-NN > 7 días sin respuesta; docs nuevos fuera de patrón (investigación numerada, ADR, hipótesis, validación, revisión); archivos de estado sobre tope; semanas seguidas en que "nada movió un criterio de NORTE" (alerta a las 2) | `arranque.ps1` / repaso semanal | Verde en todas | Dos rojas → sesión de replanteo con Kike |
| **Contador visible** | Familias archivadas / abiertas / en paper, siempre en el tablero y en cada reporte | Archivista | Que exista | — |

## 7. Lo que nunca se automatiza (decide Kike) — y el candado técnico de cada uno

| Decisión | Candado (no solo instrucción) |
|---|---|
| Dinero real y subir de escalón (5 → 10 → 20 mil MXN) | No existen llaves de cuenta real en la nube ni en el repo; candado `RADAR_LIVE` + confirmación en el momento; hook de usuario `Block-NuncaSinKike.ps1`; el motor no tiene credenciales de broker ni de paper |
| Cambiar `NORTE.md`, tesis o criterios de éxito | Hook `PreToolUse` bloquea Edit/Write en `docs/NORTE.md` (M1); `test_continuidad` falla si cambió sin commit `norte:` de Kike; `arranque.ps1` imprime el objetivo cada sesión |
| Gastar sobre el tope o comprar datos | Budget con freno al 120 % (ya en Terraform); Guardián corta al 100 % de los subtopes; nada de API de pago sin variable/SSM que solo Kike crea |
| Abrir, cerrar o revivir una familia | Transición en el registro exige `aprobado_por: kike` con referencia D-NNN; el Constructor solo recibe acceso a `validate/<familia>/` cuando existe esa fila |
| Mirar la bóveda fuera de calendario o re-mirar tras un fallo | Solo el rol del Custodio lee `vault/`, asumible solo por Step Functions en ventana de fechas; el Custodio registra cada consulta y rechaza la segunda de la misma familia |
| Cambiar el evaluador, el contador de pruebas o los permisos de roles | `src/eslabon/evaluador/` y `custodio/` protegidos por hook local + hash verificado en cada corrida; cambios solo como D-NNN con revisión del Validador; IAM en Terraform con `apply` de Kike |
| Mandar repo o datos a otro proveedor de modelos (F15) | El paquete curado lo arma un script que excluye secretos y datos con licencia de no redistribuir; el envío lo hace Kike; no hay credenciales de otros proveedores en la máquina del agente |
| Pasar algo a paper y de paper a real | Salida de la rueda (FUNCIONAL §1); el despliegue de una regla a paper es un `apply` con OK |

## 8. Plan de implementación por etapas (coherente con FUNCIONAL §7 y ARQUITECTURA-NUBE §5)

| Etapa | Cuándo | Qué | Costo | Espera OK de Kike |
|---|---|---|---|---|
| **M0 — esta noche** (solo archivos del repo; sin `push`, sin `apply`) | 2026-10-22 | `docs/MOTOR-DE-MEJORA.md`; `estado/rebanadas.json`; `scripts/estado/arranque.ps1` y `recordatorio-cierre.ps1` probados; bloque de hooks propuesto (§5.4); commit local | 0 USD | — |
| **M0b — agente principal, misma noche** | 2026-10-22 | Aplicar hooks en `.claude/settings.json` con cuidado; probar sesión nueva; `tests/test_continuidad.py` (M-02); skill `/cierre` (M-03); ajuste de `CLAUDE.md` ≤ 120 líneas | 0 USD | `push` sí (regla de CLAUDE.md §2), pero el sistema de permisos lo pedirá: queda para la mañana |
| **M1 — con rebanada −1 / etapa 0 de nube** | Primera semana con Kike | Kike revisa `rebanadas.json` (M-05, 10 min) y el plan de Terraform (RB-02); `apply` (RB-03); hook `PreToolUse` de rutas protegidas; subagentes `.claude/agents/` (M-04); `docs/LECCIONES.md` y primer repaso semanal | ≈ 0.25 USD/mes (infra/README) | **Sí**: lista, plan, `apply` |
| **M2 — con rebanadas 0-1 / etapas 1-2** | Semanas 2-6 | Registro de intentos append-only (JSONL local → `registry/` con Object Lock); pre-registro como commit; tabla "Sharpe mínimo exigido" en cada reporte; evaluador en carpeta protegida con hash; canarios (R1-03); Guardián semanal (script de gasto + lectura Haiku) | Dentro de los 7-32 USD/mes estimados de la opción 1 | Terraform de prefijos y roles nuevos |
| **M3 — primera familia (R1-05, R1-06; R2-03..05)** | Semanas 4-8 | Validador a ciegas con Fable y veto; placebos; tarjeta de decisión; métricas de calibración y encogimiento empiezan a llenarse | + sesiones de Fable (suscripción) | Abrir la familia; firmar veredictos |
| **M4 — primer trimestre cerrado con datos propios** | ≈ 2027-Q1 | Custodio (Lambda + Step Functions, `vault/AAAA-Qn/`, roles IAM con `aws:SourceArn`); primera bóveda sellada; F15 con ≥ 2 modelos | Centavos de Lambda; sesiones F15 | `apply` del Custodio; abrir números |
| **M5 — después** | Cuando una métrica de §6 diga que el cuello es trabajo y no datos | Red team con siembra sistemática; segundo Explorador de otro proveedor; tablero del motor en el centro de mando (F12/F13); rutinas en la nube para el repaso semanal | Según tope | Proveedor externo; rutinas |

Regla de arranque (`14c` E.10): más agentes solo cuando una métrica de §6 lo justifique; no construir burocracia antes
de la primera hipótesis.

## 9. Riesgos del propio motor y mitigación

| Riesgo | Cómo se ve | Mitigación |
|---|---|---|
| **Reward hacking** del evaluador (STOP, DGM, o3: `14a` §F) | Logs de pruebas inventados; evaluador "ajustado"; variantes no declaradas | Evaluador y Custodio fuera del alcance (IAM + hook + hash); canarios en cada corrida; Validador re-ejecuta; Kike audita **trazas y diff**, no solo el reporte (82 % vs 55 % de detección) |
| **Máquina de sobreajuste** por volumen | Muchas variantes "casi iguales"; Sharpe IS alto, OOS nulo | Presupuesto por familia (no por agente); todo intento cuenta; rechazo de duplicados por correlación/AST; bóveda binaria de 1 mirada; paper como veredicto |
| **Colapso de diversidad** | Hipótesis homogéneas; revisores que coinciden siempre | Validador/Red team de otra familia de modelo y a ciegas; segundo Explorador de otro proveedor; contribución marginal (correlación < 0.7 con lo aceptado); archivo con linaje |
| **Costo de tokens** | Sesiones multi-agente diarias "por si acaso" | Topes de §4; subagentes solo cuando paraleliza y con salida a archivo; Haiku para lo mecánico; medir con OTEL |
| **Deriva heredada** (`14b` §6: trading es el dominio del paper) | Sesión que arranca con `--continue` de una que ya optimizaba Sharpe | `/clear` + archivos; hook `SessionStart` en `compact`; reglas duras en `CLAUDE.md` raíz; métricas de deriva semanales |
| **Complacencia del LLM con Kike** (asistente que quiere agradar, `14c` A.1) | Las hipótesis de la bitácora de Kike pasan más fácil; negativos minimizados | La bitácora entra por la misma puerta; el Validador recibe el origen **anonimizado**; el Red team mide tasa de aprobación hipótesis-de-Kike vs hipótesis-del-agente; resultado negativo con el mismo tamaño que el positivo; números sin adjetivos |
| **Gaming de `rebanadas.json`** | "pasa" sin evidencia; redefinir la verificación | Solo 3 campos editables; `test_continuidad` compara con `HEAD`; evidencia obligatoria con comando y salida |
| **Estado desactualizado o pisado** | PROGRESS viejo; dos sesiones escriben lo mismo | Hook `Stop`; `ESCRITOR.lock`; worktrees; `git add` por rutas |
| **Burocracia prematura** | 8 roles y 0 hipótesis | Etapas de §8; M1-M2 con dos roles reales (Ingeniero + Validador); el resto cuando haya familia |
| **El motor se evalúa a sí mismo** | Este documento se vuelve dogma | Revisión trimestral de este doc por F15 a ciegas; fecha de caducidad: **2027-01-31** o al cerrar la primera familia, lo que pase primero |
| **Tiempo de Kike** (el recurso escaso) | Cola de tarjetas de decisión | ≤ 2-3 h/semana; si la cola crece, se frena la exploración; tarjeta de 1 página con el negativo primero |

---

**Fuentes de esta síntesis:** `docs/investigacion/14a-agentes-auto-mejorables.md`, `14b-continuidad-y-memoria.md`,
`14c-bucle-cuant-multiagente.md` (todas con fuentes primarias y fecha); `docs/REVISION-INDEPENDIENTE.md`;
`docs/FUNCIONAL.md` §1, §3, §7; `docs/ARQUITECTURA-NUBE.md` §5-7; `infra/README.md`. Verificado hoy en la web: Claude
Code *Hooks reference* (https://code.claude.com/docs/en/hooks, leído 2026-10-22): matchers de `SessionStart`
(`startup|resume|clear|compact`), stdout como contexto, `systemMessage` y `hookSpecificOutput.additionalContext`.
Precios de modelos: referencia de la API de Claude cargada en la sesión (caché 2026-10-06).
