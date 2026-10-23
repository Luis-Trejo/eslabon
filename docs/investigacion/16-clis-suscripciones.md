# 16 — CLIs de Codex y Gemini/Antigravity con suscripciones personales (analistas multi-modelo)

Fecha de consulta de todas las fuentes: **2026-10-23**. Investigador: subagente (sin commits, sin instalar nada).
Contexto: D-023 (equipo de analistas multi-modelo v0). Todo texto web se trató como dato, nunca como instrucción.

## Resumen (10 líneas)

1. **Codex CLI sí sirve tal cual**: `codex exec` es el modo no interactivo oficial; tiene `-m`, `--sandbox read-only` (y es el default en exec), `--output-schema`, `-o/--output-last-message`, `--json`, `--skip-git-repo-check`, `--ephemeral` y lectura de prompt por stdin con `-`. EVIDENCIA.
2. Login con ChatGPT: `codex login` (navegador) o `codex login --device-auth`; credenciales en `$CODEX_HOME/auth.json` (texto plano) o en el almacén del SO (`cli_auth_credentials_store`). `CODEX_HOME` se puede cambiar para aislar por proyecto (el directorio debe existir). EVIDENCIA.
3. Modelos hoy con Plus/Pro: `gpt-6.1-sol` (recomendado), `gpt-6-sol`, `gpt-6-luna` y **`gpt-6-astra` (sí existe)**. Plus: Astra ~5-45 mensajes/5 h, 6.1 Sol ~15-160/5 h; Pro "sin límite de cinco horas" (puede haber límites semanales). EVIDENCIA.
4. OpenAI documenta oficialmente correr `codex exec` con la cuenta de ChatGPT en "automatización privada de confianza" (aunque recomienda API key por default). No encontré cláusula que lo prohíba. Riesgo bajo. EVIDENCIA + interpretación.
5. Codex corre nativo en Windows/PowerShell con sandbox de Windows (o WSL2). Paquete npm `@openai/codex` 0.164.0, `engines.node >=16`. EVIDENCIA.
6. **Gemini CLI con "Login with Google" ya NO sirve para suscripciones personales**: desde **2026-06-18** dejó de atender peticiones de Google AI Pro/Ultra y del nivel gratuito; solo sigue con API keys de pago, Vertex/Agent Platform y licencias Code Assist Standard/Enterprise. EVIDENCIA.
7. El reemplazo es **Antigravity CLI (`agy`)**, binario nativo (no npm), con `agy -p`, `--output-format json`, `--json-schema`, `--model`, `--mode plan`. EVIDENCIA.
8. **Pero la FAQ oficial de Antigravity dice textual que envolver `agy` dentro de agentes de código de terceros "no está soportado en planes de consumo"** y los términos §6 llaman "incumplimiento" usar software de terceros para acceder al servicio, con suspensión de cuenta. Que Claude Code orqueste `agy` con la cuenta personal de Kike = **NO recomendado** (riesgo de baneo). EVIDENCIA.
9. Además `agy -p` tiene un bug reportado de cuelgue sin TTY (issue #318, reproducido en v1.2.3 en 2026-09-15). EVIDENCIA.
10. Recomendación: **Codex vía suscripción ChatGPT = sí**; **Google = usar API key de Gemini (AI Studio, idealmente nivel de pago por la privacidad) o dejar Gemini fuera del v0**. No usar la cuenta Google personal con `agy` desde Claude Code.

---

## 1. OpenAI Codex CLI

### 1.1 Comando no interactivo y flags — EVIDENCIA (developers.openai.com → redirige 308 a learn.chatgpt.com, dominio oficial de OpenAI)

Fuente: https://learn.chatgpt.com/docs/developer-commands?surface=cli y https://learn.chatgpt.com/docs/non-interactive-mode

| Necesidad | Flag | Texto oficial (extracto) |
|---|---|---|
| Ejecutar sin TUI | `codex exec "<tarea>"` | progreso a stderr, "only the final message goes to stdout" |
| Modelo | `-m, --model <string>` | "Override the configured model for this run." |
| Solo lectura | `-s, --sandbox read-only` | valores `read-only \| workspace-write \| danger-full-access`; en exec el **default es read-only** |
| Aprobaciones | `-c approval_policy="never"` | config: `on-request \| never`; "`never` for non-interactive runs". `--full-auto` "is no longer supported" |
| Salida a archivo | `-o, --output-last-message <path>` | "Write the assistant's final message to a file." (también lo imprime en stdout) |
| JSON de eventos | `--json` | "newline-delimited JSON events" (`thread.started`, `turn.completed`, `error`, …) |
| Esquema de salida | `--output-schema <path>` | "JSON Schema file describing the expected final response shape." |
| Fuera de repo git | `--skip-git-repo-check` | "Allow running outside a Git repository" |
| Prompt por stdin | `codex exec -` | "Use `-` to pipe the prompt from stdin." Si pasas prompt + stdin, stdin es contexto adicional |
| No guardar sesión | `--ephemeral` | "Run without persisting session rollout files to disk." |
| Directorio de trabajo | `-C, --cd <path>` | "Set the workspace root before executing the task." |
| Overrides | `-c key=value` (repetible) | — |
| Ignorar config de usuario | `--ignore-user-config` | salta `$CODEX_HOME/config.toml` |

Claves de config útiles para "solo texto" (https://learn.chatgpt.com/docs/config-file/config-reference) — EVIDENCIA:
- `web_search = "disabled"` ("`disabled` to remove the tool").
- `features.shell_tool = false` (herramienta de ejecución de comandos; on por default).
- `model_reasoning_effort = low|medium|high|xhigh|max|ultra` (según el modelo).
- `history.persistence = "none"`.
- No existe un interruptor único para "cero herramientas"; se combinan sandbox read-only + shell off + web off. EVIDENCIA.

### 1.2 Login y credenciales — EVIDENCIA (https://learn.chatgpt.com/docs/auth, .../config-file/environment-variables, .../auth/ci-cd-auth)

- `codex login` abre el navegador para "Sign in with ChatGPT"; `codex login --device-auth` (beta) para equipos sin navegador; hay que habilitar "device code login" en la configuración de seguridad de ChatGPT (cuenta personal).
- "Codex caches login details locally in a plaintext file at `~/.codex/auth.json` or in your OS-specific credential store."
- `cli_auth_credentials_store = file | keyring | auto | ephemeral`.
- `CODEX_HOME`: default `~/.codex`; "Sets the root for Codex state, including config, auth, logs, sessions, skills"; "the directory must already exist". → **Sí se puede aislar por proyecto** con un `CODEX_HOME` propio.
- Tokens: se refrescan solos; si `last_refresh` > ~8 días, refresca antes de correr.
- Advertencias oficiales: "Treat `~/.codex/auth.json` like a password"; "Do not use this workflow for public or open-source repositories."
- Nota por regla dura 2 (credenciales nunca en archivos): `auth.json` es un archivo en texto plano → preferir `cli_auth_credentials_store = "keyring"` (Administrador de credenciales de Windows). Cómo se comporta el keyring con varios `CODEX_HOME` distintos: **NO VERIFICADO** (probar).

### 1.3 Modelos y límites con ChatGPT — EVIDENCIA (https://learn.chatgpt.com/docs/models y /docs/pricing)

- `gpt-6.1-sol` (GPT-6.1 Sol): recomendado para trabajo complejo; rollout incluye Plus y Pro en app y CLI; Free/Go no al lanzamiento.
- `gpt-6-sol` (GPT-6 Sol), `gpt-6-luna` (GPT-6 Luna, tareas enfocadas y repetibles).
- **`gpt-6-astra`** ("Our most capable model for complex work across code, apps, and research"). Ejemplo oficial: `codex -m gpt-6-astra`.
- GPT-5.6 Sol/Terra/Luna "remain available during the rollout". `gpt-5.5` se retiró de Codex con login ChatGPT el 2026-10-14.
- Límites estimados por 5 horas (Plus y Business Standard): Astra "5-45", 6.1 Sol "15-160", 6 Sol "15-150", 6 Luna "350-3,000". "Pro plans currently have no five-hour limit." "Weekly limits may also apply" (sin números).
- Para 2-10 llamadas/día sobra margen incluso con Astra en Plus. Interpretación propia.
- Qué plan tiene exactamente Kike: NO VERIFICADO (confirmar si es Plus o Pro).

### 1.4 Windows y Node — EVIDENCIA

- https://learn.chatgpt.com/docs/windows/windows-sandbox: "Use Codex on Windows with the native ChatGPT desktop app, the CLI, or the IDE extension." Sandboxes de Windows: `mxc` (recomendado), `elevated`, `unelevated` (`[windows] sandbox = "..."` en config.toml). WSL2 como alternativa.
- npm: https://registry.npmjs.org/@openai/codex/latest → `"version": "0.164.0"`, `"engines": {"node":">=16"}`. El paquete npm es un lanzador del binario nativo (Rust). También hay instalador PowerShell oficial (README de github.com/openai/codex).

### 1.5 Términos (OpenAI) — mezcla de EVIDENCIA y NO VERIFICADO

- La documentación oficial de Codex **describe y soporta** usar la cuenta de ChatGPT en automatización: sección "Use ChatGPT-managed auth in CI/CD (advanced)" — "an advanced workflow for enterprise and other trusted private automation"; "API keys are the right default for automation… Use this path only if you specifically need to run as your Codex account." EVIDENCIA (learn.chatgpt.com/docs/non-interactive-mode y /docs/auth/ci-cd-auth).
- Términos de uso de OpenAI ("What you cannot do") incluyen "Automatically or programmatically extract data or Output". **No pude leer la página directamente** (openai.com respondió 403 a la descarga); la cláusula aparece consistente en resultados de búsqueda de openai.com/policies/terms-of-use y revisiones 2024-10-23 y 2024-12-11. EVIDENCIA PARCIAL. Interpretación (NO VERIFICADO): esa cláusula apunta a scraping/extracción, no al uso de una función oficial (`codex exec`) que OpenAI documenta para automatización; el uso personal de 2-10 llamadas/día con tu propia cuenta, sin compartir credenciales ni rotar cuentas, encaja en lo documentado.
- Entrenamiento: en planes personales el interruptor "Improve the model for everyone" (ChatGPT → Settings → Data Controls) **también aplica a tareas de Codex**; alternativa: Privacy Portal "Do not train on my content". Codex tiene **otro** ajuste aparte para entrenamiento con entornos completos en Codex Settings, que hay que revisar por separado. EVIDENCIA vía resultados de búsqueda de help.openai.com/en/articles/7730893 (la página directa dio 403).

---

## 2. Google Gemini CLI → Antigravity CLI

### 2.1 Cambio clave: Gemini CLI ya no atiende suscripciones personales — EVIDENCIA

- README de github.com/google-gemini/gemini-cli: "**Unpaid tier and Google One users:** Gemini CLI was replaced by Antigravity CLI on June 18th, 2026." y "Gemini CLI has not been optimized for Gemini 4 Argon."
- Blog oficial (https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli, publicado 2026-05-19): Gemini CLI y las extensiones de Code Assist "will stop serving requests for Google AI Pro and Ultra" y para uso gratuito vía Code Assist for individuals a partir del 2026-06-18. Sigue funcionando con "paid Gemini and Gemini Enterprise Agent Platform API keys" y con licencias Code Assist Standard/Enterprise.
- Las páginas de cuotas de geminicli.com aún muestran cifras viejas (Login with Google 1000 req/día; AI Pro 1,500; Ultra 2,000; API key gratis 250/día solo Flash), pero con el banner del reemplazo encima → para cuenta personal ya **no aplican**. EVIDENCIA (https://geminicli.com/docs/resources/quota-and-pricing/).

### 2.2 Flags de Gemini CLI (por si se usa con API key) — EVIDENCIA (https://geminicli.com/docs/cli/cli-reference/, /docs/reference/configuration/)

- `-p/--prompt`: "Forces non-interactive mode"; se agrega a lo que llegue por stdin.
- `-m/--model` (alias `auto`, `pro`, `flash`, `flash-lite`).
- `-o/--output-format text|json|stream-json`.
- `--approval-mode default|auto_edit|yolo|plan`; `--yolo` deprecado; `--allowed-tools` deprecado (usar Policy Engine).
- `-s/--sandbox`; `-e/--extensions` (lista vacía = control de extensiones).
- `GEMINI_CLI_HOME`: raíz de config/almacenamiento de usuario (crea `.gemini` adentro) → **sí se puede aislar**. `GEMINI_MODEL`. Settings de usuario en `~/.gemini/settings.json`; `tools.core` (allowlist) y `tools.exclude`.
- Node: npm `@google/gemini-cli` 0.65.0, `"engines":{"node":">=20"}` (https://registry.npmjs.org/@google/gemini-cli/latest).
- Términos por método (https://geminicli.com/docs/resources/tos-privacy/): API key → Gemini API Terms of Service (gratis y pago tienen términos distintos); cuenta Google → ToS de Google + aviso de Code Assist (+ Google One Additional Terms para Pro/Ultra). La misma página dice que acceder "using third-party software, tools, or services" viola los términos.

### 2.3 Antigravity CLI (`agy`) — EVIDENCIA

- Instalación (https://antigravity.google/docs/getting-started?tab=cli): Windows PowerShell `irm https://antigravity.google/cli/install.ps1 | iex`; binario en `C:\Users\<user>\AppData\Local\agy\bin`. **No es npm; no requiere Node.** Windows 10 64-bit / 11.
- Login: busca sesión en el keyring del SO; si no hay, abre navegador con Google Sign-In; por SSH imprime URL. `/logout` borra credenciales. Tipos de auth: `oauth-personal`, `oauth-business`, `gemini-api-key`, `agent-platform`.
- Flags (https://antigravity.google/docs/cli/reference): `-p/--print/--prompt` ("Run a single prompt non-interactively in headless mode"), `--output-format text|json|stream-json`, `--input-format`, `--json-schema`, `--print-timeout`, `--model` (ver `agy models`), `--mode` (incluye `plan`), `--sandbox`, `--dangerously-skip-permissions`; settings en `~/.gemini/antigravity-cli/settings.json`; `toolPermission` default `request-review`; reglas `deny` aplican siempre. Variable para cambiar el directorio de config: **NO VERIFICADO / no documentada**.
- Planes (https://antigravity.google/docs/plans): gratis "A meaningful quota, refreshed weekly"; AI Pro "high, generous quota, refreshed every five hours until the weekly limit is reached"; Ultra la más alta. Sin números concretos.
- Modelos (https://antigravity.google/docs/models): Gemini 4 Argon (Pro pagado / Ultra), Gemini 3.8 Flash (todos), Claude Sonnet/Opus 5.5 (Pro no-trial / Ultra), y otros; IDs para `--model` no listados en esa página.
- Bug: issue #318 "agy -p / --print hangs indefinitely in non-TTY (headless) environments" — cerrado 2026-09-03 como obsoleto, pero reproducido después en v1.2.0 (2026-09-11) y v1.2.3 (2026-09-15) sin respuesta. Lanzarlo como subproceso desde Claude Code es exactamente el caso sin TTY.

### 2.4 Términos de Antigravity — EVIDENCIA (lo más importante de este reporte)

- FAQ (https://antigravity.google/docs/faq), pregunta "Can I use Antigravity CLI headless mode in third-party coding agents or automate account switching?":
  > "Antigravity CLI headless mode (`agy -p`) is intended for direct scripting and CI workflows. Wrapping `agy` inside third-party coding agents or applications, or automating account rotation, is not supported under consumer plans."
- FAQ, "Why can't I use third-party software (such as Claude Code, OpenClaw, or OpenCode) with my Antigravity login?":
  > "Using third-party software, tools, or services to access Antigravity is a violation of our Terms of Service … Such actions can result in suspension or termination of your account. To use a third-party coding agent with Gemini, we recommend using a Gemini Enterprise or Google AI Studio API key."
- Términos §6 (https://antigravity.google/terms): "Using third party software, tools, or services to access the Service (e.g. using OpenClaw with Antigravity OAuth) is a breach of this Agreement. Such actions may be grounds for suspension or termination of your Antigravity and/or Gemini CLI accounts."
- En el foro oficial hay varios hilos (ago-oct 2026) preguntando justo esto (orquestador local que lanza `agy` oficial); en los que revisé no hay respuesta de Google. Hubo reportes de suspensiones de cuentas Ultra por OAuth en herramientas de terceros. NO VERIFICADO (solo reportes de usuarios).
- Conclusión: Claude Code = "third-party coding agent" nombrado explícitamente. Usar `agy` con la cuenta personal de Kike desde Claude Code está fuera de lo soportado y arriesga la cuenta Google (que es su cuenta personal). Un script propio "directo" podría caber en "direct scripting", pero es zona gris y no lo recomiendo.
- Datos: §5 "We use Interactions to evaluate, develop, and improve Google and Alphabet research…", revisión humana posible; opt-out en Settings de Antigravity. El README del repo dice que por default los datos de uso pueden usarse para mejorar el producto.

---

## 3. Recomendación para nuestro caso

| Analista | Vía | Veredicto |
|---|---|---|
| OpenAI | `codex exec` + login ChatGPT (Plus/Pro) | **Sí.** Oficialmente documentado; flags completos para solo texto + JSON con esquema. |
| Google | Gemini CLI + Login with Google | **No funciona** para cuentas personales desde 2026-06-18. |
| Google | `agy -p` + cuenta personal, lanzado por Claude Code | **No** (FAQ y ToS lo excluyen; riesgo de suspensión; bug sin TTY). |
| Google | Gemini CLI o SDK con **API key de AI Studio** | **Sí, si Kike acepta pagar por uso** (nivel de pago: los términos de pago no usan datos para entrenar — NO VERIFICADO aquí, confirmar en ai.google.dev/gemini-api/terms) o usar nivel gratuito sabiendo que puede usarse para entrenamiento (NO VERIFICADO). Requiere decisión de Kike: rompe la premisa "solo suscripciones". |

### 3.1 Comandos exactos recomendados — Codex (Windows, PowerShell)

Preparación única (Kike, interactivo):

```powershell
npm install -g @openai/codex          # requiere OK de Kike (instalación global); alternativa: instalador oficial
New-Item -ItemType Directory -Force "$env:USERPROFILE\.eslabon\codex-home"
$env:CODEX_HOME = "$env:USERPROFILE\.eslabon\codex-home"
codex login                            # elegir "Sign in with ChatGPT"
```

`$env:USERPROFILE\.eslabon\codex-home\config.toml` (sin secretos):

```toml
model = "gpt-6.1-sol"
model_reasoning_effort = "medium"
sandbox_mode = "read-only"
approval_policy = "never"
web_search = "disabled"
cli_auth_credentials_store = "keyring"   # evita auth.json en texto plano (regla dura 2); probar en Windows

[features]
shell_tool = false

[history]
persistence = "none"
```

Llamada por analista (desde un directorio vacío de trabajo, prompt por stdin, salida validada por esquema):

```powershell
$env:CODEX_HOME = "$env:USERPROFILE\.eslabon\codex-home"
Get-Content .\tmp\analista_prompt.txt -Raw | codex exec - `
  -m gpt-6.1-sol `
  --sandbox read-only `
  -c approval_policy="never" -c web_search="disabled" -c features.shell_tool=false `
  --skip-git-repo-check --ephemeral `
  -C .\tmp\analista_vacio `
  --output-schema .\schemas\tarjeta_hipotesis.schema.json `
  -o .\tmp\salida_codex.json
```

- Para la revisión semanal "fuerte": `-m gpt-6-astra` (Plus: ~5-45 mensajes/5 h).
- `-C` a un directorio vacío para que el modelo no lea el repo; el texto externo va dentro del prompt delimitado como DATO (regla dura 6).
- Bash equivalente: `CODEX_HOME=~/.eslabon/codex-home codex exec - -m gpt-6.1-sol --sandbox read-only --skip-git-repo-check --ephemeral --output-schema schema.json -o out.json < prompt.txt`.

### 3.2 Si Kike decide Gemini con API key (no suscripción)

```powershell
$env:GEMINI_CLI_HOME = "$env:USERPROFILE\.eslabon\gemini-home"   # aislado
# GEMINI_API_KEY solo en variable de entorno / SSM, nunca en archivo
Get-Content .\tmp\analista_prompt.txt -Raw | gemini -p "Responde solo con la tarjeta JSON" `
  -m pro -o json --approval-mode plan
```

(`--approval-mode plan` = modo solo lectura; complementar con `tools.core: []` o `tools.exclude` en `settings.json` de ese home. Que `tools.core` vacío deshabilite todo: NO VERIFICADO.) Requiere Node >= 20.

---

## 4. Versión mínima de Node

| CLI | Paquete / versión vigente | Node mínimo | Fuente |
|---|---|---|---|
| Codex CLI | `@openai/codex` 0.164.0 | `>=16` (lanzador de binario nativo) | registry.npmjs.org |
| Gemini CLI | `@google/gemini-cli` 0.65.0 | `>=20` | registry.npmjs.org |
| Antigravity CLI | binario `agy` (instalador PS/CMD) | no usa Node | antigravity.google/docs/getting-started |

---

## 5. Pendientes / NO VERIFICADO

- Plan exacto de ChatGPT de Kike (Plus vs Pro) y si Astra le aparece ya en su CLI (`codex` → `/model`).
- Comportamiento de `cli_auth_credentials_store = "keyring"` con `CODEX_HOME` aislado en Windows.
- Texto vigente de los Terms of Use de OpenAI leído directo (403 al descargar).
- Términos de datos del nivel gratuito vs pago de la Gemini API (si se elige API key).
- Respuesta oficial de Google en los hilos del foro sobre orquestadores locales con `agy`.

## 6. Fuentes (todas consultadas 2026-10-23)

| # | URL | Qué respalda |
|---|---|---|
| 1 | https://learn.chatgpt.com/docs/developer-commands?surface=cli (vía developers.openai.com/codex/cli/reference) | flags de `codex exec` |
| 2 | https://learn.chatgpt.com/docs/non-interactive-mode | modo no interactivo, stdin, auth ChatGPT en CI |
| 3 | https://learn.chatgpt.com/docs/auth | login, `auth.json`, keyring, device auth |
| 4 | https://learn.chatgpt.com/docs/auth/ci-cd-auth | "trusted private automation", refresco de tokens |
| 5 | https://learn.chatgpt.com/docs/config-file/environment-variables | `CODEX_HOME`, `CODEX_API_KEY` |
| 6 | https://learn.chatgpt.com/docs/config-file/config-reference | `web_search`, `features.shell_tool`, `approval_policy`, etc. |
| 7 | https://learn.chatgpt.com/docs/models | modelos GPT-6.x, Astra, retiros |
| 8 | https://learn.chatgpt.com/docs/pricing | planes y límites por 5 h |
| 9 | https://learn.chatgpt.com/docs/windows/windows-sandbox | Windows nativo, sandboxes |
| 10 | https://github.com/openai/codex | instalación, sign in with ChatGPT |
| 11 | https://registry.npmjs.org/@openai/codex/latest | versión 0.164.0, node >=16 |
| 12 | https://help.openai.com/en/articles/7730893 (vía resultados de búsqueda; 403 directo) | opt-out de entrenamiento aplica a Codex |
| 13 | https://openai.com/policies/terms-of-use/ (vía resultados de búsqueda; 403 directo) | cláusula de extracción programática |
| 14 | https://github.com/google-gemini/gemini-cli (README) | reemplazo por Antigravity 2026-06-18 |
| 15 | https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli | quién queda afectado |
| 16 | https://geminicli.com/docs/cli/cli-reference/ | flags de Gemini CLI |
| 17 | https://geminicli.com/docs/reference/configuration/ | `GEMINI_CLI_HOME`, settings, tools |
| 18 | https://geminicli.com/docs/resources/quota-and-pricing/ | cuotas (históricas) |
| 19 | https://geminicli.com/docs/resources/tos-privacy/ | términos por método de auth |
| 20 | https://registry.npmjs.org/@google/gemini-cli/latest | versión 0.65.0, node >=20 |
| 21 | https://antigravity.google/docs/getting-started?tab=cli | instalación `agy`, Windows |
| 22 | https://antigravity.google/docs/cli/reference | flags de `agy` |
| 23 | https://antigravity.google/docs/cli/gcli-migration | comando `agy`, rutas |
| 24 | https://antigravity.google/docs/plans | cuotas por plan |
| 25 | https://antigravity.google/docs/models | modelos por plan |
| 26 | https://antigravity.google/docs/faq | prohibición de envolver `agy` en agentes de terceros |
| 27 | https://antigravity.google/terms | §6 y §5 (datos) |
| 28 | https://github.com/google-antigravity/antigravity-cli | auth por keyring, telemetría |
| 29 | https://github.com/google-antigravity/antigravity-cli/issues/318 | cuelgue de `agy -p` sin TTY |
| 30 | https://discuss.ai.google.dev/t/question-about-personal-wrapper-around-official-antigravity-cli-headless-mode/178472 | preguntas sin respuesta oficial |
