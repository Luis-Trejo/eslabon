# 06 — Infraestructura y costos (respaldo, VPS 24/7, volumen de datos, alertas y tableros)

**Fecha de la investigación:** 2026-10-21
**Proyecto:** radar-mercados (plataforma personal de datos de mercado y paper trading)
**Contexto:** la PC principal (Windows 11, RTX 5080, 32 GB RAM) hace el trabajo pesado: lakehouse local con DuckDB + Parquet. La nube solo sirve de **respaldo** y, si hace falta, de **VPS chico** para correr paper trading 24/7.

> **Convención:** **[E]** = EVIDENCIA, dato tomado de una fuente oficial o de un listado público, con número de fuente.
> **[Est]** = ESTIMACIÓN propia con los supuestos explícitos. **[R]** = reportado por terceros (blogs o foros) y pendiente de verificar en la fuente oficial.
> Todos los precios están en USD salvo que diga EUR, no incluyen impuestos y se consultaron el 2026-10-21. Los precios cambian: confírmalos antes de contratar.

---

## 1. Almacenamiento de respaldo del lakehouse

### 1.1 Precios de lista

| Proveedor / clase | Almacenamiento (USD/GB-mes) | Egress a internet | Operaciones | Nivel gratis | Notas |
|---|---|---|---|---|---|
| **Cloudflare R2 Standard** | **0.015** [E1] | **Gratis** [E1] | Clase A 4.50 USD/millón; clase B 0.36 USD/millón [E1] | 10 GB-mes, 1 M de clase A y 10 M de clase B al mes [E1] | API compatible con S3; DuckDB lo lee con `httpfs` |
| Cloudflare R2 Infrequent Access | 0.010 [E1] | Gratis; la recuperación cuesta 0.01 USD/GB [E1] | Clase A 9.00 USD/millón; clase B 0.90 USD/millón [E1] | Sin nivel gratis (solo aplica a Standard) [E1] | Tiene duración mínima de 30 días (verificar) |
| **Backblaze B2** | **0.00695** (6.95 USD/TB) [E2] | Gratis hasta 3x el almacenamiento promedio del mes; después 0.01 USD/GB [E2] | Clases A, B y C gratis; clase D 0.004 USD por cada 10,000, con 2,500 diarias gratis [E2] | Primeros 10 GB siempre gratis [E2] | Sin mínimos de tamaño ni de duración [E2]. Compatible con S3 |
| AWS S3 Standard (us-east-1) | 0.023 (primeros 50 TB) [R3][R4] | 100 GB/mes gratis sumando todos los servicios de AWS [E5]; después ~0.09 USD/GB [R3] | PUT 0.005 USD/1,000; GET 0.0004 USD/1,000 [E5 el GET; R3 el PUT] | Créditos de hasta 200 USD para cuentas nuevas (plan gratis de 6 meses) [E5] | La página oficial no se pudo leer completa; los precios vienen de agregadores |
| AWS S3 Standard-IA | 0.0125 [R3] | Igual que S3 Standard, más 0.01 USD/GB de recuperación [R3] | Más caras que en Standard | — | Mínimo de 30 días y de 128 KB por objeto [R3] |
| Google Cloud Storage Standard (regional en EE. UU.) | 0.020 [R6] | 100 GB/mes gratis desde Norteamérica dentro del nivel gratis [E7]; después ~0.12 USD/GB [Est] | No pude confirmar las tarifas oficiales de clase A/B | 5 GB-mes, 5,000 operaciones de clase A y 50,000 de clase B, solo en us-east1, us-west1 y us-central1 [E7] | Nearline 0.010, Coldline 0.004, Archive 0.0012 [R6] |

### 1.2 Costo mensual con volúmenes realistas [Est]

Supuestos: los volúmenes salen de la sección 3 (el lakehouse “núcleo” pesa unos 50 GB; con features, snapshots y fundamentales, unos 200 GB). Se cargan menos de 10,000 objetos al mes, así que las operaciones cuestan prácticamente nada. Se considera una restauración completa al año.

| Proveedor | 50 GB/mes | 200 GB/mes | Restaurar 50 GB una vez |
|---|---|---|---|
| Backblaze B2 | (50-10) × 0.00695 ≈ **0.28 USD** | ≈ **1.32 USD** | 0 USD (cabe en el 3x) |
| Cloudflare R2 Standard | (50-10) × 0.015 ≈ **0.60 USD** | ≈ **2.85 USD** | 0 USD |
| R2 Infrequent Access | ≈ 0.50 USD | ≈ 2.00 USD | ≈ 0.50 USD (recuperación) |
| AWS S3 Standard | ≈ 1.15 USD | ≈ 4.60 USD | 0 USD si cabe en los 100 GB gratis; si no, ~0.09 USD/GB |
| AWS S3 Standard-IA | ≈ 0.63 USD | ≈ 2.50 USD | ≈ 0.50 USD + egress |
| GCS Standard (us-east1) | (50-5) × 0.02 ≈ 0.90 USD | ≈ 3.90 USD | 0 USD si cabe en los 100 GB gratis |

**Conclusión [Est]:** con estos volúmenes cualquier opción cuesta menos de 5 USD al mes. Por precio puro gana **B2**. **R2** conviene si vas a **leer el lakehouse desde fuera** (desde el VPS, un tablero publicado o DuckDB remoto), porque no cobra egress en ningún caso. Mi recomendación es **R2 o B2 como respaldo principal**; S3 y GCS solo se justifican si ya usas ese ecosistema. Herramientas: `rclone sync` o `restic` (con cifrado y deduplicación) apuntando al endpoint S3.

---

## 2. VPS o VM barata para paper trading 24/7

### 2.1 Requisitos [Est]

- **Cliente REST de Alpaca + Python:** 512 MB a 1 GB de RAM alcanza; con 1 vCPU sobra.
- **IB Gateway (Java):** la JVM más Xvfb (necesita una pantalla virtual en Linux) más IBC más Python consumen en la práctica de 1 a 1.5 GB. Lo **mínimo razonable son 2 GB de RAM**; lo cómodo, 4 GB. Hay imágenes de Docker comunitarias (por ejemplo `gnzsnz/ib-gateway`) que ya traen IB Gateway + IBC + Xvfb [Est/R].
- Latencia: para horizontes de días da igual. Una región en Virginia o NY es lo ideal, pero un VPS en Europa (~80–100 ms a NJ) también funciona.

### 2.2 Opciones y precios

| Opción | Especificaciones | Precio mensual | Región cercana a NY | ¿Corre IB Gateway? | Notas |
|---|---|---|---|---|---|
| **Oracle Cloud Always Free, Ampere A1** | Hasta 2 OCPU Arm y 12 GB RAM en total (1,500 OCPU-h y 9,000 GB-h al mes); 200 GB de block volume; 10 TB/mes de egress [E8] | **0 USD** [E8] | Solo en tu *home region*, que puede ser us-ashburn-1 [E8] | Sí, sobrado (Java corre en Arm64) | **Riesgos [E8]:** errores de “out of host capacity” al crearla, y Oracle **reclama instancias inactivas** si en 7 días el CPU p95, la red y la memoria están todos por debajo de 20 %. Un bot de paper trading está casi siempre ocioso, así que corre riesgo. [R] Pasar la cuenta a Pay-As-You-Go (sin usar recursos de pago) evita la reclamación |
| Oracle Always Free, AMD Micro | 1/8 OCPU, 1 GB RAM, 50 Mbps (hasta 2 instancias) [E8] | 0 USD | Home region | Justo. Mejor solo para Alpaca | — |
| GCP e2-micro (Always Free) | e2-micro, 30 GB de disco estándar, 1 GB/mes de egress [E7] | 0 USD | us-east1 (Carolina del Sur) [E7] | No recomendable (1 GB RAM) | Sirve para Alpaca + Python |
| **AWS Lightsail** | 1 GB/2 vCPU/40 GB/2 TB: **7 USD** (5 USD solo IPv6). 2 GB/2 vCPU/60 GB/3 TB: **12 USD** (10 USD solo IPv6) [E9] | 7–12 USD | us-east-1 (Virginia) | Sí, con el plan de 2 GB | Precio fijo con IPv4 incluido. Antes de elegir solo IPv6, confirma que los endpoints del bróker lo soporten [Est] |
| AWS EC2 t4g.small (Graviton) | 2 vCPU, 2 GiB | Cómputo ~0.0168 USD/h ≈ 12.3 USD [R10] + IPv4 pública (~3.6 USD) + EBS gp3 de 20 GB (~1.6 USD) ≈ **17–18 USD** [Est] | us-east-1 | Sí | **Prueba gratis de 750 h/mes de t4g.small hasta el 31-dic-2026** [E11]. Solo quedan unos 2 meses, después se cobra |
| **DigitalOcean Basic** | 1 GiB/1 vCPU/25 GiB/1 TB: **6 USD**. 2 GiB/1 vCPU/50 GiB/2 TB: **12 USD**. 2 GiB/2 vCPU: 18 USD [E12] | 6–18 USD | NYC1/NYC3 (la página de precios no confirma qué planes hay en cada región) | Sí, con 2 GB | Sencillo y con precio predecible |
| Hetzner US (Ashburn/Hillsboro), CPX11 | 2 vCPU, 2 GB, 40 GB, 1 TB de tráfico [E13] | **17.99 EUR** [E13] | Ashburn (ASH1) | Sí | Hetzner **subió precios dos veces en 2026** (abril y junio); en EE. UU. la subida reportada llega hasta 3.1x [R14]. **Ya no es la opción barata en EE. UU.** |
| Hetzner EU, CX23 | 2 vCPU, 4 GB, 40 GB, 20 TB [E15] | 5.99 EUR [E15] | No (NBG1/HEL1, en Alemania y Finlandia) | Sí | La página lo marcaba como “currently unavailable” el 2026-10-21 [E15]. Si hay stock, es la mejor relación RAM/precio pagada |

**Recomendación [Est]:**
1. **Gratis:** Oracle A1 en us-ashburn-1 (4 GB y 1 OCPU bastan), con un healthcheck y respaldo de la config. Hay que mitigar el riesgo de reclamación.
2. **Pagado, predecible:** Lightsail de 12 USD (2 GB) o DigitalOcean de 12 USD (2 GiB) en Virginia/NYC.
3. **Solo Alpaca (sin IB Gateway):** Lightsail de 7 USD, DigitalOcean de 6 USD o el e2-micro gratis de GCP.

### 2.3 IB Gateway: reinicios, 2FA e IBC

| Tema | Detalle | Tipo |
|---|---|---|
| Reinicio diario | TWS/IB Gateway se cierra o reinicia todos los días a la hora configurada en *Global Configuration → Lock and Exit*. Para la API, IBKR recomienda “Never lock” + “Auto restart” | [E16] (documentación de IBKR, vista vía buscador; el fetch directo dio 403) |
| Reautenticación semanal | Con auto-restart, la sesión dura toda la semana: “authentication is only required the first time during the week that TWS or Gateway run after 01:00 ET on Sunday”. El domingo IB expira las credenciales y hay que volver a iniciar sesión | [E17] |
| 2FA | Cada login completo manda una alerta a **IBKR Mobile** que hay que aceptar en unos **3 minutos** o el login se atora [E17]. Los reinicios diarios no piden 2FA; el login del domingo sí [R18] | [E17]/[R18] |
| Cuentas paper | [R] Varios usuarios reportan que el usuario de paper trading no pide 2FA, o que se puede excluir la 2FA de trading. Verifícalo con tu cuenta | [R18] |
| **IBC** (IbcAlpha/IBC, open source) | Arranca Gateway o TWS sin intervención, llena el login, acepta diálogos, maneja el reinicio diario (`AutoRestartTime`) y el cierre programado (`ClosedownAt`), y reintenta la 2FA (`ReloginAfterSecondFactorAuthenticationTimeout=yes`, `TWOFA_TIMEOUT_ACTION=restart`). Usa la versión **offline** de Gateway, porque la autoactualizable no funciona con IBC. En Windows, inícialo desde el Programador de tareas con `/INLINE` | [E17] |
| Client Portal / Web API (alternativa) | La sesión expira tras ~5 minutos sin peticiones, así que hay que llamar a `/tickle` periódicamente | [R18] (FAQ de autenticación de IBKR) |
| **Alpaca** | API REST/WebSocket con API key; no hay gateway ni 2FA de sesión. Para paper trading 24/7 es **mucho más simple** que IB | [Est] |

**Implicación operativa [Est]:** con IB necesitas aceptar la 2FA en el celular **cada domingo** después de la 01:00 ET (o tener un usuario paper sin 2FA). Monta una alerta de “Gateway caído” con Telegram o ntfy (sección 4).

---

## 3. Volumen de datos en Parquet (zstd)

### 3.1 Cifras publicadas (Massive, antes Polygon.io, flat files `us_stocks_sip`)

| Dataset | Formato | Tamaño publicado por día de mercado | Fuente |
|---|---|---|---|
| `minute_aggs_v1` (todas las acciones de EE. UU., incluye horario extendido) | CSV gzip, un archivo diario; columnas `ticker, volume, open, close, high, low, window_start (ns), transactions` | 2017-08: ~13 MB. 2024-02: 18–20 MB. 2025-04/05: 19–28 MB. 2025-10: 22–26 MB. Día corto (2025-07-03): 12.9 MB | [E19] |
| `day_aggs_v1` (todas las acciones de EE. UU.) | CSV gzip, un archivo diario | 2020-11: ~175–181 kB. 2022-08: ~206–213 kB. 2025: ~210–223 kB. 2026-06/07: ~313–322 kB. 2003: ~130 kB | [E20] |

Databento no publica tamaños por año para `ohlcv-1m`. Cobra por GB y su API `metadata.get_cost` da el costo exacto por dataset, símbolos y rango [E21]. No encontré una cifra publicada en GB.

### 3.2 Estimación: barras de 1 minuto, ~5,000–8,000 acciones, 5 años [Est]

**Enfoque A, a partir de lo publicado:** 1,260 días de mercado × ~21 MB promedio ≈ **26 GB en CSV gzip** para todo el universo de Massive (unos 10–12k tickers con ETFs, warrants y horario extendido 04:00–20:00).

**Enfoque B, de abajo hacia arriba:**
- Supuestos: 6,500 tickers, solo horario regular (390 min) y un **llenado promedio de 40–60 %** (las small caps no operan cada minuto). Eso da 1.0–1.5 M filas por día y **1.3–1.9 mil millones de filas** en 5 años.
- Esquema: `ticker` (diccionario), `ts` int64, OHLC float64, `volume` int64, `trades` int32.
- Si se ordena por (ticker, ts), con zstd nivel 3–9 y codificación delta o diccionario en `ts`/`ticker`, quedan **~10–20 bytes por fila**. Guardar precios como float32 o como enteros escalados reduce más.
- Resultado: **13–38 GB**.

**Cifra para planear:** **20–40 GB**; reserva **50 GB**. Con horario extendido y todo el universo, súbele a 40–60 GB.

### 3.3 Estimación: barras diarias de todo el universo, 20 años [Est]

- A partir de lo publicado: 5,040 días × ~0.2 MB ≈ **1 GB en CSV gzip** [E20 + Est].
- De abajo hacia arriba: ~8–12k tickers activos por día, incluyendo deslistados, dan ~50–60 M filas. A 15–30 B/fila en Parquet zstd salen **0.8–1.8 GB**.
- **Cifra para planear: 1–2 GB.** Es irrelevante para el costo; cabe completo en RAM de DuckDB.

### 3.4 Total del lakehouse [Est]

| Capa | GB |
|---|---|
| Diarias 20 años | 1–2 |
| 1 minuto, 5 años | 20–40 |
| Features, señales, snapshots de backtest y fundamentales | 10–100 (depende de cuántas versiones guardes) |
| **Total** | **~50–150 GB**. El respaldo cuesta **menos de 1–3 USD al mes** en B2 o R2 |

---

## 4. Alertas y tableros

### 4.1 Notificaciones

| Opción | Costo | Límites | Pros / contras |
|---|---|---|---|
| **Bot de Telegram** | Gratis: los bots mandan mensajes “at no cost” [E22] | ~1 mensaje/s por chat; 20 mensajes/min en grupos; ~30 mensajes/s en envío masivo [E22] | Se configura en minutos (BotFather + `sendMessage` por HTTP). Soporta botones, imágenes y gráficas. **Recomendado** |
| **ntfy.sh** | Gratis sin cuenta (el nombre del topic hace de contraseña). Planes: Supporter 5 USD/mes, Pro 10, Business 20 [E23] | Supporter: 2,500 mensajes/día y 3 topics reservados; Pro: 20,000/día [E23] | Basta un `curl -d "msg" ntfy.sh/<topic>`. **Self-hosting** posible (Apache 2.0/GPLv2) [E23]. Usa un topic difícil de adivinar |
| **Pushover** | **4.99 USD pago único por plataforma** (iOS, Android o escritorio); prueba de 30 días [E24] | 10,000 mensajes/mes gratis por usuario [E24] | Muy confiable, con prioridades y alertas “emergency”. Teams: 5 USD/usuario/mes [E24] |

**Recomendación [Est]:** Telegram como canal principal (alertas de señales y resumen diario) y ntfy como canal técnico (healthcheck del Gateway o del VPS). Si quieres alertas críticas que se salten el modo silencio, Pushover por 4.99 USD pago único.

### 4.2 Tableros locales sobre DuckDB

| Herramienta | Licencia / costo | Integración con DuckDB | Fortalezas | Debilidades |
|---|---|---|---|---|
| **Streamlit** | Apache 2.0, gratis [Est] | Nativa vía Python (`duckdb.connect()` + pandas/polars/arrow) [Est] | Lo más rápido para un tablero interactivo en Python. Reutiliza el código del pipeline y facilita gráficas de velas (plotly) y controles | Se re-ejecuta todo el script en cada interacción (se mitiga con `st.cache_data`). No trae alerting |
| **Evidence** | MIT, open source [E25]. Evidence Studio es la opción hospedada [E25] | Fuente DuckDB; genera un sitio estático con SQL + markdown [E25/Est] | Reportes versionables en git (SQL + markdown) con look profesional. Ideal para un “informe diario del radar” | Menos interactivo. La documentación actual empuja hacia su warehouse gestionado (Studio) [E26]; vigila el rumbo del proyecto OSS |
| **Grafana OSS** | AGPLv3, gratis [Est] | Plugin `motherduck-duckdb-datasource` (mantenido por MotherDuck) que lee archivos DuckDB locales y MotherDuck. **Requiere Grafana ≥ 10.4, Linux con glibc** (en Docker usa una imagen Ubuntu, no Alpine) y es un **plugin no firmado** que hay que permitir [E27] | Series de tiempo, **alerting integrado** (puede mandar a Telegram) y monitoreo del bot y del VPS | En Windows hay que correrlo en Docker o WSL. Con DuckDB pueden chocar los bloqueos de archivo si otro proceso escribe al mismo tiempo (usa `read_only` o copias) [Est] |

**Recomendación [Est]:** **Streamlit** como tablero principal de exploración, señales y portafolio paper. **Grafana** solo si quieres monitoreo operativo y alertas sobre métricas (Docker en la PC o en el VPS). **Evidence** es opcional, para un reporte diario o semanal estático.

---

## 5. Resumen de decisiones sugeridas [Est]

| Decisión | Opción recomendada | Costo mensual estimado |
|---|---|---|
| Respaldo del lakehouse | Backblaze B2 (más barato) o Cloudflare R2 (sin egress, ideal si se lee remoto) + `restic`/`rclone` | < 1–3 USD |
| VPS 24/7 | Oracle A1 Always Free (us-ashburn-1); plan B: Lightsail o DigitalOcean de 2 GB | 0 USD / 12 USD |
| Broker para paper 24/7 | Alpaca (REST, sin gateway) para empezar; IB Gateway + IBC después | 0 USD |
| Alertas | Telegram + ntfy | 0 USD |
| Tablero | Streamlit (+ Grafana opcional) | 0 USD |

---

## Fuentes

Todas se consultaron el 2026-10-21.

1. [E1] Cloudflare R2 Pricing — https://developers.cloudflare.com/r2/pricing/
2. [E2] Backblaze B2 Cloud Storage Pricing — https://www.backblaze.com/cloud-storage/pricing
3. [R3] Upstash, “AWS S3 Pricing Explained (2026)” — https://upstash.com/blog/aws-s3-pricing-explained-2026 ; CloudBurn, “Amazon S3 Pricing” — https://cloudburn.io/blog/amazon-s3-pricing
4. [R4] Filebase, “AWS S3 Pricing in 2026” — https://filebase.com/blog/aws-s3-pricing-in-2026-what-youll-actually-pay/
5. [E5] Amazon S3 Pricing (página oficial; sus tablas no se renderizaron, solo se extrajeron el GET de 0.0004 USD/1,000, los 100 GB de egress gratis y los créditos de 200 USD) — https://aws.amazon.com/s3/pricing/
6. [R6] Eon, “Google Cloud Pricing” — https://www.eon.io/blog/google-cloud-pricing ; nOps, “Google Cloud Storage Pricing” — https://www.nops.io/blog/google-cloud-storage-pricing/ (la página oficial https://cloud.google.com/storage/pricing no se pudo leer)
7. [E7] Google Cloud Free Tier features — https://docs.cloud.google.com/free/docs/free-cloud-features
8. [E8] Oracle Cloud, Always Free Resources — https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
9. [E9] Amazon Lightsail Pricing — https://aws.amazon.com/lightsail/pricing/
10. [R10] Holori, precio de AWS t4g.small en us-east-1 — https://calculator.holori.com/aws/ec2/t4g.small/us-east-1
11. [E11] Amazon EC2 T4g instances (prueba gratis de t4g.small hasta el 31-dic-2026) — https://aws.amazon.com/ec2/instance-types/t4/
12. [E12] DigitalOcean Droplet Pricing — https://www.digitalocean.com/pricing/droplets
13. [E13] Hetzner Cloud, Regular Performance (precios en EUR, incluye ubicaciones en EE. UU.) — https://www.hetzner.com/cloud/regular-performance/
14. [R14] heise, “Up to 200 percent: Hetzner adjusts prices again” — https://heise.de/-11333037 ; Northflank, “Hetzner cloud server price increases” — https://northflank.com/blog/hetzner-cloud-server-price-increases ; WZ-IT, “Hetzner price increase June 2026” — https://wz-it.com/en/blog/hetzner-price-increase-june-2026-cpx-ccx-alternatives/
15. [E15] Hetzner Cloud, Cost-Optimized — https://www.hetzner.com/cloud/cost-optimized/
16. [E16] IBKR, “Weekly reauthentication” (configurar TWS/IB Gateway) — https://www.interactivebrokers.com/docs/excel/dde/best-practice-configure-tws-ib-gateway-for-dde/weekly-reauthentication.md (contenido visto vía buscador; el fetch directo dio 403)
17. [E17] IBC User Guide (IbcAlpha/IBC) — https://github.com/IbcAlpha/IBC/blob/master/userguide.md
18. [R18] QuantRocket, “Auto Restart with Two Factor Authentication” — https://support.quantrocket.com/t/auto-restart-with-two-factor-authentication/2167 ; QuantConnect, “New approach to authentication refresh” — https://www.quantconnect.com/announcements/19751/new-approach-to-authentication-refresh/ ; IBKR Web API, Authentication FAQ — https://www.interactivebrokers.com/docs/web-api/web-api-v-1-0-documentation/authentication/authentication-frequently-asked-questions
19. [E19] Massive (antes Polygon.io), Flat Files, Stocks Minute Aggregates (listados mensuales, p. ej. 2025/10, 2025/04, 2024/02, 2017/08) — https://massive.com/docs/flat-files/stocks/minute-aggregates.md y https://massive.com/docs/flat-files/stocks/minute-aggregates/2025/10
20. [E20] Massive, Flat Files, Stocks Day Aggregates (listados 2003, 2020/11, 2022/08, 2025/01–05, 2026/06–07) — https://massive.com/docs/flat-files/stocks/day-aggregates/2025/01
21. [E21] Databento Pricing y documentación — https://databento.com/pricing ; https://databento.com/docs/examples/equities/equities-introduction
22. [E22] Telegram Bots FAQ (límites de envío) — https://core.telegram.org/bots/faq
23. [E23] ntfy.sh, precios — https://ntfy.sh/#pricing
24. [E24] Pushover Pricing — https://pushover.net/pricing
25. [E25] Repositorio de Evidence (MIT) — https://github.com/evidence-dev/evidence
26. [E26] Evidence docs, Data sources (Evidence Warehouse / Studio) — https://docs.evidence.dev/core-concepts/data-sources/duckdb
27. [E27] MotherDuck docs, integración con Grafana (plugin DuckDB) — https://motherduck.com/docs/integrations/bi-tools/grafana/
