# 02 — Corea del Sur, Hong Kong y China continental (Stock Connect): acceso desde México vía API

**Fecha de la investigación:** 2026-10-21
**Proyecto:** radar-mercados (trading algorítmico personal)
**Perfil:** persona física, residente fiscal en México, no es persona estadounidense (*US person*), opera automatizado vía API.

> **Convención de etiquetas**
> - **[E#]** = EVIDENCIA: dato tomado de una fuente oficial (regulador, bolsa, página de comisiones o comunicado del bróker) con número de fuente.
> - **[M#]** = MARKETING: afirmación promocional del bróker ("institutional-grade", "seamless", etc.). Sirve de contexto, no como dato duro.
> - **[R#]** = reportado por prensa o terceros serios (Korea Herald, Korea Times, despachos, PwC). Razonablemente confiable, pero no es la fuente primaria.
> - **[NV]** = NO VERIFICADO: viene de conocimiento previo o de fuentes contradictorias. Hay que confirmarlo antes de meterlo al código.
>
> Horas convertidas a **hora del centro de México (CDMX, UTC-6, sin horario de verano desde 2022)**. Corea = UTC+9 (15 h de diferencia), Hong Kong/China = UTC+8 (14 h de diferencia). Ningún país de los tres cambia de horario.
> No se abrió ninguna cuenta ni se usaron credenciales. Las páginas de IBKR se leyeron como HTML público el 2026-10-21.

---

## 0. Resumen ejecutivo

1. **Corea cambió mucho en 2025-2026 y ya se puede operar desde México.** El 7 de mayo de 2026 Interactive Brokers abrió el acceso a acciones de la **KRX** para "clientes elegibles en todo el mundo", incluido explícitamente "US and countries served by IB LLC". Solo quedan excluidos los residentes de Corea y los clientes de IB Japón e IB India [E1]. El 30 de junio de 2026 sumó **Nextrade** (ATS) con SmartRouting entre ambos venues [E2]. Hay API (TWS/IB Gateway/Client Portal) [E1]. Esto funciona sobre el nuevo régimen de **cuentas ómnibus** para extranjeros: IBKR opera con Samsung Securities como custodio local [R3][R4][E5].
2. **El IRC (registro de inversionista extranjero) está abolido desde el 14-dic-2023** y se reemplazó por el LEI/pasaporte [E6][E7]. Con la cuenta ómnibus, el cliente final de IBKR no tramita nada ante el regulador coreano. El que lleva registros y reportes es el titular de la ómnibus [E5].
3. **La venta en corto en Corea se reanudó por completo el 31-mar-2025** [E8]. Que un minorista extranjero pueda hacer corto vía IBKR/ómnibus está **NO VERIFICADO**. Hay que asumir que no, hasta probarlo en paper/cuenta real.
4. **Fricción clave en Corea:** impuesto a la venta (STT) de **0.20 % total en KOSPI** (0.05 % STT + 0.15 % impuesto especial agrícola) y de **0.20 % en KOSDAQ** desde el 1-ene-2026 [R9][R10]. Encima va la comisión IBKR de 0.06 % (mín. KRW 4,000) [E11]. Ida y vuelta: ~0.32 % + spread. Eso mata estrategias de alta rotación.
5. **Hong Kong (HKEX) es el mercado asiático más fácil desde México vía IBKR:** comisión fija de 0.08 % (mín. HKD 18) [E11], datos L1 **gratis** para no residentes de China continental con permisos HK [E12], pero **stamp duty de 0.1 % por lado** [R13]. El costo ida y vuelta ronda 0.37 % (fija) o 0.31 % (escalonada).
6. **Stock Connect Northbound (acciones A):** IBKR sí lo ofrece ("China Connect trading permissions") con comisión 0.08 %/mín. CNH 15 [E11][R14]. Pero: **no hay day trading** (lo que compras hoy lo vendes hasta T+1) [R15], ChiNext/STAR quedan reservados a inversionistas profesionales institucionales [E16], hay cuota diaria y límites de ±10 %. Además, **no pude verificar** que IB LLC (la entidad que atiende a México) habilite China Connect a personas físicas.
7. **OFAC/NS-CMIC (EO 14032):** prohíbe comprar a **personas estadounidenses** [R17]. A un mexicano no estadounidense no le aplica directamente, pero el bróker (IB LLC es entidad de EE. UU.) puede bloquear esos valores. Riesgo operativo **NO VERIFICADO**.
8. **Proxies vía ETFs de EE. UU.** (EWY, FXI, MCHI, KWEB): la vía más simple para backtesting y operación en horario mexicano. Sin STT ni stamp duty directos, con buena liquidez y en horario de NYSE. A cambio, cobran gastos anuales de ~0.59-0.74 % [NV] y tienen descalce de horario (el subyacente ya cerró).

**Viabilidad desde México:** Hong Kong directo = **ALTA** · Corea directo (IBKR) = **MEDIA-ALTA** (sube a alta si el STT no te importa) · Stock Connect = **MEDIA-BAJA** · ETFs proxy = **ALTA**.

---

## 1. Corea del Sur (KRX: KOSPI / KOSDAQ, y Nextrade)

### 1.1 Registro de inversionista extranjero (IRC) → LEI: estado 2026
- La FSC anunció que desde el **14 de diciembre de 2023** se abolía el requisito de registro previo de inversionista extranjero (IRC), vigente desde 1992 [E6]. Para personas físicas el identificador pasa a ser el pasaporte y para entidades, el LEI. Clearstream lo resume así: los que entran por primera vez necesitan LEI y los que ya tenían IRC siguen usándolo [R18].
- En junio de 2024 la FSC reportó que la medida ya estaba aumentando la apertura de cuentas de extranjeros [E7].
- **Estado 2026:** sigue abolido. No encontré ninguna reversión. Para un cliente de IBKR es irrelevante, porque opera dentro de la ómnibus del bróker (ver 1.2).

### 1.2 Cuentas ómnibus (el cambio que habilita a IBKR)
- **Guía de la FSC (27-nov-2025)** [E5]:
  - La primera ómnibus para extranjeros se abrió en agosto de 2025 (Hana Securities con Emperor Securities). Samsung Securities y Yuanta llegaron después, vía sandbox regulatorio.
  - La FSC planeaba quitar, para diciembre de 2025, la restricción de que solo filiales o accionistas mayores de corredurías coreanas podían tener ómnibus.
  - El titular extranjero de la ómnibus debe guardar los registros por cliente final durante 10 años y reportarlos cada mes (a más tardar el día 10) al bróker coreano.
  - Los dividendos y los votos se manejan a nivel del titular de la ómnibus (KSD los asigna en bloque).
- **Korea Herald (9-may-2026):** Samsung Securities e IBKR arrancaron un piloto de ómnibus extranjera desde EE. UU. Kiwoom se asoció con Webull, Mirae y Toss van en camino, y la FSC cuenta 7 corredurías locales preparando el servicio. El límite que reservaba la apertura de ómnibus a unas cuantas entidades se abolió en enero de 2026 [R3].
- **Korea Herald (14-jun-2026):** IBKR lanzó en mayo "el primer servicio ómnibus para extranjeros con Samsung Securities". Los extranjeros ya movieron más de 6 billones de wones (~USD 3.9 mil millones) por el sistema. Los reguladores planean extender la ómnibus a ETFs y ETNs [R4]. **Implicación:** hoy los **ETFs listados en Corea podrían no estar disponibles** vía ómnibus [NV].
- IBKR también invirtió 15 mil millones de wones en Next Securities [R4].

### 1.3 Límites de propiedad extranjera por sector
- Siguen existiendo topes por ley sectorial [R19][R20]:
  - Telecomunicaciones: 49 % (p. ej., SK Telecom, KT, LG Uplus).
  - Radiodifusión: cable/satélite 49 %; TV abierta cerrada.
  - KEPCO: 40 %. Korea Gas: 30 %.
  - Aerolíneas y transporte: menos de 50 %.
- En 2023 el gobierno empezó a revisar los topes de 33 empresas. **No encontré una reforma promulgada en 2026** [R19].
- Implicación práctica [NV]: cuando una emisora llega a su tope extranjero, los extranjeros solo pueden comprar a otros extranjeros y la orden puede rechazarse. El algoritmo debe excluir o marcar esas emisoras.

### 1.4 Venta en corto
- La prohibición total (nov-2023) terminó: **se reanudó por completo el 31-mar-2025** [E8]. Condiciones [E8]:
  - Los institucionales necesitan un sistema electrónico antinaked o registrar el préstamo antes de la orden, además de controles internos verificados por la correduría.
  - Préstamos con plazo de 90 días, renovables hasta 12 meses (también para minoristas).
  - Colateral minorista: 105 %.
  - Monitoreo central (NSDS) de KRX.
  - Designación de "acciones con corto sobrecalentado", que se quedan sin corto al día siguiente.
  - Sanciones fuertes: 4-6x la ganancia ilícita y cárcel si pasa de KRW 5 mil millones.
- **Enforcement 2026:** en enero de 2026 multaron a 6 firmas por 3.97 mil millones de wones por naked short [R21].
- En Nextrade, las órdenes de venta en corto **solo se permiten en sesión regular (09:00-15:20 KST)** [R22].
- **Para un mexicano vía IBKR: NO VERIFICADO.** Ni el comunicado ni las páginas de IBKR mencionan corto en KRX [E1][E23]. Supuesto de diseño: **solo largos** hasta probarlo.

### 1.5 Horario (KST → CDMX)
| Sesión | KST | CDMX | Fuente |
|---|---|---|---|
| Regular KRX (continua; cierre por subasta 15:20-15:30) | 09:00-15:30 | **18:00-00:30** (día anterior en México) | [NV]: KRX/terceros, confirmar en KRX |
| After-hours KRX **continua** (nueva, desde 14-sep-2026; solo órdenes límite, ±30 %, sin ETFs/ETNs) | 16:00-20:00 | 01:00-05:00 | [R24] |
| Pre-market KRX 07:00-08:00 | propuesto en ene-2026, **sin fecha confirmada** | — | [R25] |
| Nextrade pre-market / regular / after-market | 08:00-08:50 / 09:00-15:20 / 15:30-20:00 | 17:00-17:50 / 18:00-00:20 / 00:30-05:00 | [E2][E26] |

- KRX apunta a una plataforma integrada de 12 h diarias para finales de 2027 [R25].
- **Ventaja para México:** la sesión regular cae de noche (18:00-00:30). Es operable con un bot 24/7 en VPS, pero no "a mano".

### 1.6 Tick size y límites de precio
- **Límite diario: ±30 % sobre el precio base** (normalmente el cierre previo), vigente desde el 15-jun-2015. ETFs apalancados: el límite se multiplica por el apalancamiento (2x → 60 %). No aplica a ELW ni a derechos de suscripción [E27].
- Tick size unificado (KOSPI = KOSDAQ desde 2023) [R28][NV, confirmar contra KRX]:

| Precio (KRW) | Tick |
|---|---|
| < 2,000 | 1 |
| 2,000 – < 5,000 | 5 |
| 5,000 – < 20,000 | 10 |
| 20,000 – < 50,000 | 50 |
| 50,000 – < 200,000 | 100 |
| 200,000 – < 500,000 | 500 |
| ≥ 500,000 | 1,000 |

- Las órdenes con precio fuera de tick se rechazan [R28]. También hay "volatility interruption" (VI) por acción, que aplica igual en el after-hours nuevo [R24].
- Lote: 1 acción [NV].

### 1.7 Impuestos
- **Securities Transaction Tax (solo al vender), desde 1-ene-2026:**
  - **KOSPI:** 0.05 % STT + 0.15 % impuesto especial agrícola = **0.20 %**.
  - **KOSDAQ:** 0.20 % (de 0.15 % en 2025).
  - Fuentes [R9][R10][R29]. EY reportó "0.20 % KOSPI" porque suma ambos componentes; no es contradicción. En 2025 KOSPI era 0 % + 0.15 %.
- **Retención a dividendos:**
  - Tasa sin tratado: 20 % + 10 % de impuesto local = **22 %** [R30].
  - **Tratado México-Corea: 15 %** para cartera (0 % con ≥10 % del capital) [R30]. Si el 1.5 % de impuesto local se suma encima del 15 % está **NO VERIFICADO**.
  - En la práctica, vía ómnibus el bróker podría retener la tasa sin tratado (22 %) si no se documenta la residencia. Desde 2026, el pagador debe entregar a la oficina fiscal la solicitud y la evidencia del beneficiario efectivo [R30]. **Supuesto conservador: 22 %.**
- **Ganancias de capital de no residentes:** en Corea suelen estar exentas para minoritarios (<25 %) que venden en bolsa [NV]. La regla general para no residentes es el menor entre 11 % del precio de venta y 22 % de la ganancia [R31]. En México hay que declararlas (ver §6).

### 1.8 Brókers con acceso a KRX para un mexicano
| Bróker | ¿Acepta México? | ¿KRX? | API | Notas |
|---|---|---|---|---|
| **Interactive Brokers (IB LLC)** | Sí, México se atiende normalmente vía IB LLC [NV: confirmar en onboarding] | **Sí, desde 7-may-2026** (+2,700 valores; derivados coreanos) [E1]. Nextrade desde 30-jun-2026 (~650 valores) [E2] | TWS API / IB Gateway / Client Portal Web API ("API access for algorithmic trading strategies") [E1] | Excluye residentes de Corea, IBSJ e IBIN [E1][E23] |
| Webull (vía Kiwoom) | Webull México existe, pero **no sé si ofrece Corea** [NV] | Piloto con Kiwoom [R3] | Webull OpenAPI [NV] | Sin verificar |
| Saxo | **No encontré evidencia de que acepte residentes mexicanos** en 2026 [R32] | Históricamente no ofrecía KRX [NV] | OpenAPI | Descartado por ahora |
| moomoo/Futu | **No acepta México** (mercados: EE. UU., CA, SG, AU, JP, MY, NZ) [R33] | — | — | Descartado |

**Costos IBKR Corea** [E11] (página de comisiones Asia-Pacífico, consultada 2026-10-21):
- **Solo hay plan escalonado (Tiered)**; el plan fijo dice "N/A".
- Tier I (≤ KRW 2,250 millones al mes): **0.06 % del valor, mínimo KRW 4,000 por orden** (~USD 3). Tiers II-IV: 0.05 % / 0.04 % / 0.03 %.
- Cargos de terceros: la página lista "Third Party Pass Through Fees: None" para Corea (KRX y NXT). El STT se cobra aparte.
- **Datos de mercado:** "Korea Equities Bundle (L2)", **Fee Waived** (sin costo), "For non-Korean residents only" [E12]. Delayed: 20 min [E12].
- **FX KRW:** conversión desde 0.20 pb (0.0020 %) [E1]. Es marketing de "as low as"; aplica el mínimo de IBKR por conversión [M1].
- **Orden mínima rentable:** con KRW 4,000 de mínimo y 0.06 %, el punto de equilibrio es ~KRW 6.7 millones (~USD 4.8k) por orden. Debajo de eso la comisión pesa más de 0.06 %.

### 1.9 ETFs de EE. UU. como proxy de Corea
- **EWY** (iShares MSCI South Korea): el proxy más líquido. Gasto ~0.59 % [NV: confirmar en ishares.com]. Trae alto peso en Samsung Electronics y SK Hynix.
- Otros: FLKR (Franklin FTSE South Korea, gasto más bajo [NV]). Para semiconductores, mejor usar las acciones locales vía IBKR.
- Ventajas: horario NYSE (08:30-15:00 CDMX), sin STT coreano y con API de cualquier bróker estadounidense.
- Desventaja: el subyacente cerró ~8 h antes, así que el ETF cotiza con prima o descuento implícito.

### 1.10 Nota sobre Samsung (opcional)
- No investigué a fondo los movimientos de Samsung Electronics.
- Lo único con fuente seria: **Samsung Securities** (la correduría, no la de chips) subió casi 40 % en mayo de 2026 y tocó el límite diario. El motivo fueron las expectativas de flujos minoristas estadounidenses por la ómnibus con IBKR [R3][R4].

---

## 2. Hong Kong (HKEX directo)

### 2.1 Horario (HKT → CDMX) [E34]
| Sesión | HKT | CDMX |
|---|---|---|
| Pre-apertura (subasta) | 09:00-09:30 | 19:00-19:30 |
| Mañana (continua) | 09:30-12:00 | 19:30-22:00 |
| "Extended Morning Session" | 12:00-13:00 | 22:00-23:00 |
| Tarde (continua) | 13:00-16:00 | 23:00-02:00 |
| Subasta de cierre (CAS), cierre aleatorio | 16:00-16:08/16:10 | 02:00-02:10 |

- **Ojo con el mediodía:** la página de HKEX muestra una "Extended Morning Session" de 12:00 a 13:00. Históricamente aplica solo a los "extended trading securities", no a las acciones normales: para la mayoría hay **pausa de comida sin casación de 12:00 a 13:00** [NV, verificar con datos de ticks reales]. En la víspera de Navidad, Año Nuevo y Año Nuevo Lunar hay media sesión (solo mañana más subasta de 12:00 a 12:08/12:10) [E34].
- Desde sep-2024 HKEX opera aun con señal de tifón T8 o lluvia negra (*severe weather trading*) [NV].

### 2.2 Lote mínimo (board lot)
- **Cada acción tiene su propio board lot**, fijado por el emisor: 100, 200, 400, 500, 1,000, 2,000 acciones, etc. Ejemplo de IBKR: "400 Shares @ HKD 70" [E11].
- Los lotes impares (*odd lots*) van a un mercado aparte, con peor precio [NV].
- **El bot debe leer el lot size por contrato** (en IBKR viene en los detalles del contrato) y redondear.

### 2.3 Tick size (*minimum spread*)
- Reducción en dos fases:
  - **Fase 1 (4-ago-2025):** HKD 10-20 → spread de 0.01 (antes 0.02); HKD 20-50 → 0.02 (antes 0.05).
  - **Fase 2 (programada para el 3-ago-2026):** HKD 0.50-10 → 0.005 (antes 0.01).
  - Fuentes: [E35][E36]. No encontré la confirmación posterior al lanzamiento de la fase 2 [NV].
- Aplica a acciones, REITs y warrants de acciones. **Excluye** ETPs, deuda, CBBCs y DWs [E35].
- HK **no tiene límite diario de precio** como Corea o China. Lo que sí tiene es el VCM (*Volatility Control Mechanism*) de ±10 % en ventanas de 5 min para valores de índices principales [NV].

### 2.4 Impuestos y cargos regulatorios (por lado)
| Concepto | Tasa | Fuente |
|---|---|---|
| **Stamp duty** | **0.10 % comprador y 0.10 % vendedor**, redondeado al HKD entero hacia arriba | [R13] (Mizuho, mar-2026); HKEX/IRD como fuente primaria pendiente |
| Trading fee HKEX | 0.00565 % | [E37] |
| SFC transaction levy | 0.0027 % | [R13] |
| AFRC transaction levy | 0.00015 % | [E37] |
| Investor Compensation Levy | suspendido desde 2005 | [E37] |
| Settlement CCASS | (cargo pequeño por lado, pass-through) | [NV] |

- **Ganancias de capital:** HK no las grava [NV].
- **Dividendos:** las empresas incorporadas en HK no retienen. Las **H-shares** (empresas chinas) suelen retener 10 % a personas físicas no residentes; el tratado México-China podría cambiar la tasa [NV].
- **Corto en HK:** permitido solo en valores designados ("designated securities"), siempre cubierto, con regla de *tick* [NV]. IBKR presta acciones HK; la disponibilidad depende de cada acción.

### 2.5 Costos IBKR Hong Kong [E11][E12]
- **Comisión:**
  - **Fija: 0.08 %, mínimo HKD 18** por orden.
  - **Escalonada:** 0.05 % (≤ HKD 300 millones al mes), 0.03 %, 0.02 %, 0.015 %; mínimo HKD 18/12/8/6/4 según tier. En la escalonada los cargos de bolsa y regulatorios se cobran aparte.
- **Datos:**
  - **HKEX L1 (acciones, warrants, bonos): Fee Waived** para cuentas registradas fuera de China continental que tengan permisos de valores HK.
  - L2: **HKD 225/mes**.
  - Índices Hang Seng: HKD 22.10/mes.
  - Delayed: 15 min.
- Ejemplo IBKR (plan fijo): 400 acciones a HKD 70 = HKD 28,000 → comisión HKD 22.40 [E11].
- **Costo ida y vuelta aproximado (plan fijo):** 0.08 % × 2 + 0.10 % × 2 + ~0.017 % de cargos ≈ **0.38 %**.

### 2.6 Otros brókers para HK desde México
- **moomoo/Futu OpenAPI:** muy buena API para HK, pero **no acepta residentes en México** [R33].
- **Tiger Brokers OpenAPI:** la API se activa tras abrir y fondear la cuenta [R38]. **No encontré si acepta México** [NV]; es probable que no (opera con licencias SG/NZ/AU/US/HK).
- **Longbridge OpenAPI:** requiere cuenta en la app y luego verificación de desarrollador [R39]. **No encontré si acepta México** [NV].
- **Saxo:** sí ofrece HKEX, pero no confirmé que acepte mexicanos [R32].
- **Conclusión:** IBKR es la única vía confirmada.

---

## 3. China continental vía Stock Connect Northbound (acciones A de SSE/SZSE)

### 3.1 ¿Puede un minorista extranjero entrar vía IBKR?
- IBKR: "IBKR clients with China Connect trading permissions will be eligible to trade SSE/SZSE securities through Shanghai and Shenzhen - Stock Connect" [R14].
- La restricción de HKEX desde 2022-2023 es para **inversionistas de China continental** (ID continental). Los no residentes sí pueden entrar [R14][R40]. **Un mexicano no es "Mainland investor", así que en principio es elegible.**
- **Incertidumbre:** la documentación que encontré es de IBHK (Hong Kong). No confirmé que **IB LLC** (EE. UU./México) habilite el permiso de China Connect a personas físicas, aunque la página de comisiones de IB LLC sí lista la tarifa de "SEHK NTL y Shenzhen-Hong Kong Stock Connect" [E11]. Hay que verificarlo en Client Portal → Trading Permissions → China Connect.
- Para cada inversionista se asigna un BCAN (identificador de cliente) que HKEX pasa a las bolsas continentales [R40].

### 3.2 Reglas de operación
| Regla | Detalle | Fuente |
|---|---|---|
| **Day trading** | **Prohibido.** Lo comprado en T se puede vender a partir de T+1. HKEX hace *pre-trade checking*: necesitas tener las acciones al inicio del día para vender | [R15] |
| Liquidación | Valores en T, efectivo en T+1 (dentro del régimen Connect) | [NV] (fuentes 2014-2022) |
| Límites de precio | Main Board **±10 %**; acciones en riesgo (ST) subieron de ±5 % a **±10 % desde el 6-jul-2026**; STAR/ChiNext ±20 % | [R41] y [NV] para el resto |
| ChiNext y STAR | **Solo inversionistas profesionales institucionales** (no aplica a una persona física) | [E16] |
| Valores elegibles | Constituyentes de índices (SSE 180/380, SZSE Component/Innovation, A+H). **3,503 elegibles a fin de junio de 2026** (3,258 a fin de 2025); muchos de los nuevos son STAR/ChiNext, a los que un minorista no puede entrar | [R42] |
| Cuota diaria | **RMB 52 mil millones por enlace** (Shanghai y Shenzhen, cada uno) desde el 1-may-2018. Al agotarse se rechazan compras; las ventas siempre pasan | [R43] |
| Tipo de orden | Solo límite | [E16] |
| Lote | Compra en múltiplos de 100 acciones; los lotes impares solo se venden [NV] | |
| Corto / margen | Solo valores específicos con topes; **IBHK no ofrece préstamo de valores para Connect** | [R14][R44] |
| Propiedad extranjera | Máximo 10 % por inversionista extranjero y 30 % agregado de extranjeros por emisora; reporte al llegar a 5 %, con 3 días sin operar | [R14] |
| Días hábiles | Solo cuando ambos mercados (HK y continental) abren | [NV] |

### 3.3 Horario (CST China = HKT → CDMX) [NV, reglas SSE/SZSE]
- Subasta de apertura: 09:15-09:25 (19:15-19:25 CDMX).
- Continua: 09:30-11:30 (19:30-21:30 CDMX) y 13:00-14:57 (23:00-00:57 CDMX).
- Subasta de cierre: 14:57-15:00 (00:57-01:00 CDMX).

### 3.4 Costos (Northbound)
| Concepto | Tasa | Fuente |
|---|---|---|
| Handling fee SSE/SZSE | 0.00341 % por lado | [E45] |
| Securities management fee (CSRC) | 0.002 % por lado | [E45] |
| Transfer fee (ChinaClear) | 0.001 % por lado | [E45] |
| **Stamp duty** | **0.05 % solo vendedor** (desde 28-ago-2023) | [E45][E46] |
| Comisión IBKR | Fija 0.08 % / escalonada 0.05 % y menor; **mín. CNH 15** | [E11] |
| Retención a dividendos | 10 % | [R44] |
| Ganancias de capital en China | exentas para Connect | [R44] |
| Datos IBKR | SSE L1 (no residentes continentales) USD 26.50/mes; SZSE L1 USD 26/mes; snapshots 5 s/3 s vía HKEx USD 1/mes c/u; SSE L2 USD 35 | [E12] |

- **Costo ida y vuelta aproximado (plan fijo):** 0.16 % + 0.05 % + ~0.013 % ≈ **0.22 %**, más ~USD 53/mes de datos L1 de ambas bolsas.

### 3.5 ETFs de EE. UU. sobre China/HK como proxy
- **FXI** (iShares China Large-Cap; 50 grandes listadas en HK): gasto ~0.74 % [R47][NV].
- **MCHI** (iShares MSCI China; amplio, incluye algo de acciones A): ~0.59 % [R47][NV].
- **KWEB** (KraneShares China Internet): ~0.70 % [R47][NV].
- Otros: ASHR (CSI 300, acciones A) y CQQQ [NV].
- **Ojo:** algunos ETFs excluyen o desinvirtieron emisoras de la lista NS-CMIC. Revisar la composición.

---

## 4. Riesgos regulatorios y geopolíticos

1. **OFAC NS-CMIC (EO 14032 de 2021):**
   - Qué prohíbe: a **"United States persons"** les prohíbe *comprar* valores cotizados de empresas en la lista NS-CMIC, incluyendo derivados, ADRs y ETFs que den exposición. No prohíbe mantenerlos. La regla del 50 % no extiende la prohibición a subsidiarias no listadas [R17].
   - **A un residente mexicano que no es ciudadano, residente permanente ni está en EE. UU., no le aplica directamente.** Riesgo indirecto [NV]: IB LLC es entidad estadounidense, y si su política bloquea esos valores para todas sus cuentas, el bot recibirá rechazos.
   - Hay que mantener la lista NS-CMIC actualizada como filtro.
2. **Lista 1260H del Departamento de Defensa:** es una lista de designación, no una prohibición de inversión para particulares. Hay que vigilarla porque luego se traslada a la NS-CMIC y a los índices [NV].
3. **Outbound Investment Rule de Tesoro (2025):** aplica a personas estadounidenses y exceptúa valores cotizados en bolsa [NV]. No afecta a Kike.
4. **Corea:** riesgo de política (recuerda la prohibición total de corto de 2023-2025), cambios de STT en cada reforma fiscal, topes de propiedad extranjera y FX del won (onshore; la conversión la hace IBKR).
5. **China/HK:** suspensiones de Connect en feriados o por política, cambios de cuotas, intervención estatal ("national team") y riesgo de exclusión de índices. Riesgo de delisting en EE. UU. para ADRs (no afecta a acciones H ni A).
6. **Concentración de bróker:** todo depende de IBKR. Si IB LLC cambia de política para México, se cierran las tres vías a la vez.

---

## 5. Tabla de fricciones por mercado

| | **Corea KRX/NXT (IBKR)** | **Hong Kong HKEX (IBKR)** | **China A vía Stock Connect (IBKR)** | **ETFs EE. UU. (EWY/FXI/MCHI/KWEB)** |
|---|---|---|---|---|
| Impuesto a la venta | **0.20 %** (KOSPI 0.05 + 0.15 agrícola; KOSDAQ 0.20) [R9][R29] | Stamp duty **0.10 % por lado** (compra y venta) [R13] | Stamp duty **0.05 % solo venta** [E45] | Ninguno (SEC fee mínima en venta) |
| Comisión IBKR | Solo escalonada: 0.06 %, mín. KRW 4,000 [E11] | Fija 0.08 %, mín. HKD 18; escalonada 0.05 %+ [E11] | Fija 0.08 %, mín. CNH 15 [E11] | Normal de EE. UU. (centavos por acción) |
| Cargos de bolsa/reg. | "None" pass-through [E11] | ~0.0085 % por lado [E37] | ~0.0064 % por lado [E45] | Mínimos |
| Ida y vuelta estimado | **~0.32 %** + spread | **~0.31-0.38 %** + spread | **~0.22 %** + spread | **~0.01-0.05 %** + spread; más gasto anual de 0.59-0.74 % |
| Datos IBKR (no pro) | L2 Korea bundle **gratis** (no residentes de Corea) [E12] | L1 **gratis**; L2 HKD 225/mes [E12] | SSE L1 USD 26.50 + SZSE L1 USD 26 /mes [E12] | Bundle EE. UU. habitual |
| Horario CDMX | 18:00-00:30 regular; NXT 17:00-05:00; KRX after 01:00-05:00 | 19:30-22:00 y 23:00-02:10 | 19:30-21:30 y 23:00-01:00 | 08:30-15:00 |
| Lote | 1 acción [NV] | **Board lot por acción** (100-2,000+) | 100 acciones (compra) [NV] | 1 acción (fraccional en algunos brókers) |
| Tick | Escalonado KRW 1-1,000 [R28] | Escalonado; reducido en ago-2025 y ago-2026 [E35][E36] | CNY 0.01 [NV] | USD 0.01 |
| Límite diario | **±30 %** [E27] | Sin límite; VCM ±10 %/5 min [NV] | **±10 %** main board (STAR/ChiNext ±20 %, no accesibles) [R41] | Sin límite (LULD/circuit breakers) |
| Day trading | Permitido [NV] | Permitido | **Prohibido (T+1 para vender)** [R15] | Permitido (PDT solo si la cuenta es de EE. UU. con margen y < USD 25k) |
| Corto | Reanudado en mar-2025; **para clientes IBKR extranjeros NV** [E8] | Solo valores designados, cubierto [NV] | Muy limitado; IBHK no presta [R14] | Sí (según préstamo) |
| Retención a dividendos | 22 % sin tratado; 15 % tratado MX [R30] | 0 % (HK); ~10 % H-shares [NV] | 10 % [R44] | 10 % tratado MX-EE. UU. (W-8BEN) [NV] |
| Liquidación | T+2 [NV] | T+2 [NV] | Valores T+0 / efectivo T+1 (Connect) [NV] | T+1 |

---

## 6. Vías de acceso por bróker (resumen)

| Bróker | Corea | Hong Kong | Stock Connect | ¿Acepta México? | API |
|---|---|---|---|---|---|
| **Interactive Brokers** | ✅ KRX desde may-2026 y Nextrade desde jun-2026 [E1][E2] | ✅ [E11] | ✅ con permiso "China Connect"; elegibilidad de IB LLC **NV** [E11][R14] | ✅ (vía IB LLC) [NV detalle de entidad] | TWS API, IB Gateway, Client Portal Web API |
| Webull | Piloto Kiwoom para clientes estadounidenses [R3]; México **NV** | NV | NV | Webull México existe [NV] | OpenAPI [NV] |
| Saxo | NV | ✅ ofrece HKEX | ✅ históricamente | **NV / probablemente no** [R32] | OpenAPI |
| moomoo / Futu | No | ✅ | ✅ | **❌ No** [R33] | OpenAPI (excelente para HK) |
| Tiger Brokers | NV | ✅ | ✅ | **NV** (probablemente no) | OpenAPI [R38] |
| Longbridge | NV | ✅ | ✅ | **NV** (probablemente no) | OpenAPI [R39] |

**Lado fiscal mexicano (breve, NV, consultar con contador):**
- Las ganancias por enajenación de acciones extranjeras operadas con un bróker extranjero (no vía SIC/BMV con intermediario mexicano) normalmente **no** entran al régimen cedular del 10 %. Se acumulan en la declaración anual.
- Los dividendos extranjeros se acumulan, con acreditamiento del impuesto retenido en el extranjero dentro de los límites de ley.
- La cuenta en el extranjero se debe reportar en la declaración anual.

---

## 7. Viabilidad desde México

| Vía | Viabilidad | Justificación |
|---|---|---|
| **Hong Kong directo (IBKR)** | **ALTA** | Acceso confirmado, datos L1 gratis, API madura, sin límites diarios ni prohibición de day trading. Contras: stamp duty de 0.1 % por lado, lotes por acción y horario nocturno en México (19:30-02:10). |
| **Corea directo (IBKR, KRX+NXT)** | **MEDIA-ALTA** | Desde mayo de 2026 IB LLC lo ofrece explícitamente, con datos L2 gratis y SmartRouting KRX/NXT, más horario extendido hasta las 05:00 CDMX. Contras: STT de 0.20 % en venta, mínimo KRW 4,000, producto nuevo (ómnibus en piloto, posibles ajustes), corto no verificado, ETFs coreanos posiblemente fuera y topes de propiedad extranjera. Bueno para swing o rotación media, malo para HFT o scalping. |
| **China A vía Stock Connect (IBKR)** | **MEDIA-BAJA** | Costos razonables (~0.22 % ida y vuelta), pero sin day trading (T+1), sin ChiNext/STAR para personas físicas, cuota diaria, feriados cruzados, datos de pago (~USD 53/mes) y elegibilidad de IB LLC no confirmada. Sirve solo para estrategias de horizonte de días o más. |
| **ETFs de EE. UU. como proxy** | **ALTA** | Horario mexicano, costos de transacción mínimos, cualquier bróker y API. Contras: gasto anual de 0.59-0.74 %, exposición indirecta y desfase horario con el subyacente. Ideal como primera fase del radar y para backtesting. |

**Recomendación para radar-mercados:**
1. **Fase 1:** ETFs proxy y datos HK/KRX gratis de IBKR para construir y validar señales.
2. **Fase 2:** paper trading en HKEX y KRX con IB Gateway en VPS (las sesiones caen de 17:00 a 05:00 CDMX).
3. Dejar Stock Connect para el final, y solo si hay una estrategia de varios días que lo justifique.

---

## 8. Incertidumbres abiertas (verificar antes de codificar)

1. Que **IB LLC** habilite **China Connect** a personas físicas residentes en México. Se revisa en Client Portal → Settings → Trading Permissions.
2. **Venta en corto en KRX/NXT** para clientes extranjeros de IBKR (ómnibus).
3. Si los **ETFs/ETNs listados en Corea** ya están disponibles vía ómnibus/IBKR.
4. Tasa efectiva de **retención de dividendos coreanos** a un mexicano vía ómnibus (15 %, 16.5 % o 22 %) y si IBKR aplica el tratado.
5. Confirmación oficial (KRX/MOEF) de la estructura del STT 2026 (0.05 % + 0.15 % en KOSPI). Hoy viene de prensa y despachos, no del texto legal.
6. Que la **fase 2 de spreads HKEX** (3-ago-2026) se haya implementado, y el comportamiento real de la "Extended Morning Session".
7. Horario exacto de KRX tras el after-hours del 14-sep-2026 (si la sesión de precio de cierre de 15:40-16:00 sigue existiendo) y la fecha del pre-market de las 07:00.
8. Si IBKR bloquea valores NS-CMIC también para no estadounidenses.
9. Gastos anuales actuales de EWY/FXI/MCHI/KWEB (las cifras vienen de un agregador de baja calidad).
10. Tratamiento fiscal mexicano específico. Pedir opinión de contador.

---

## 9. Fuentes (consultadas el 2026-10-21 salvo que se indique otra fecha)

1. **[E1/M1]** Interactive Brokers, comunicado "Interactive Brokers Launches Access to Korean Equities…", Greenwich, 7-may-2026. https://www.interactivebrokers.com/en/general/about/mediaRelations/5-7-26.php
2. **[E2]** Interactive Brokers, comunicado "Interactive Brokers Expands Access to Korean Equities with Launch of Nextrade ATS", 30-jun-2026. https://www.interactivebrokers.com/en/general/about/mediaRelations/7-1-26.php
3. **[R3]** Korea Herald, nota sobre la ómnibus Samsung Securities–IBKR y Kiwoom–Webull, 9-may-2026. https://koreaherald.com/article/10734257
4. **[R4]** Korea Herald, "Global brokerage says Samsung Securities partnership helping drive strong… demand for Korean stocks", 14-jun-2026. https://www.koreaherald.com/article/10771137
5. **[E5]** FSC, "Guidelines on Omnibus Account Provided to Facilitate Domestic Stock Investment by Foreign Investors", 27-nov-2025. https://fsc.go.kr/eng/pr010101/85747
6. **[E6]** FSC, "Investing in Domestic Capital Markets Made Easier for Foreign Investors", 13-dic-2023. https://fsc.go.kr/eng/pr010101/81237
7. **[E7]** FSC, "Market Access Improved for Foreign Investors with Abolishment of Investment Registration Certificates", 21-jun-2024. https://fsc.go.kr/eng/pr010101/82511
8. **[E8]** FSC, "Stock Short Selling to be Fully Reinstated from March 31", 24-mar-2025. https://fsc.go.kr/eng/pr010101/84220 (y "Revised Rules under FSCMA…", 18-feb-2025: https://fsc.go.kr/eng/pr010101/84026)
9. **[R9]** Asia Economy (Asiae), "Securities Transaction Tax to Rise from January: KOSPI 0.05%, KOSDAQ 0.20%", dic-2025. https://view.asiae.co.kr/en/article/2025120109040485489
10. **[R10]** EY Global Tax News, "Korea enacts 2026 tax reform bill", 6-ene-2026. https://globaltaxnews.ey.com/news/2026-0126-korea-enacts-2026-tax-reform-bill (y EY, propuesta 2025: https://www.ey.com/en_gl/technical/tax-alerts/korea-announces-2025-tax-reform-proposals)
11. **[E11]** Interactive Brokers, Commissions – Stocks, ETFs and Warrants (secciones Hong Kong, South Korea), consultada 2026-10-21. https://www.interactivebrokers.com/en/pricing/commissions-stocks-asia-pacific.php
12. **[E12]** Interactive Brokers, Market Data Pricing (Asia-Pacífico y notas), consultada 2026-10-21. https://www.interactivebrokers.com/en/pricing/market-data-pricing.php
13. **[R13]** Mizuho, Market fees schedule (HK stamp duty 0.10 %, SFC levy 0.0027 %), 12-mar-2026. https://library.mizuhogroup.com/m/7bc8a2526d2d8fce/original/market-fees-schedule.pdf
14. **[R14]** IBKR Knowledge Base, "Hong Kong - China Stock Connect" (artículo 2267; no se pudo leer completo, el contenido se tomó de extractos del buscador). https://ibkb.interactivebrokers.com/article/2267
15. **[R15]** HSBC HK, China A-shares product fact sheet, y Charltons Law (reglas de pre-trade checking y no day trading). https://www.hsbc.com.hk/content/dam/hsbc/hk/docs/investments/stocks/china-a-shares/product-fact-sheet.pdf ; https://www.charltonslaw.com/shanghai-hong-kong-stock-connect-to-commence-monday/
16. **[E16]** HKEX, Stock Connect FAQ (PDF del 3-jul-2026) e Information Booklet (feb-2024): ChiNext/STAR solo para inversionistas profesionales institucionales, solo órdenes límite. https://www.hkex.com.hk/-/media/HKEX-Market/Mutual-Market/Stock-Connect/Getting-Started/Information-Booklet-and-FAQ/FAQ/FAQ_En.pdf ; https://www.hkex.com.hk/-/media/HKEX-Market/Mutual-Market/Stock-Connect/Getting-Started/Information-Booklet-and-FAQ/StockConnectFeb2024.pdf
17. **[R17]** Dorsey & Whitney, "New List of Chinese Military Companies" (EO 14032), jun-2021; Baker McKenzie Sanctions News. https://www.dorsey.com/newsresources/publications/client-alerts/2021/06/new-list-of-chinese-military-companies ; https://sanctionsnews.bakermckenzie.com/us-government-issues-executive-order-amending-ban-on-us-persons-purchasing-securities-of-certain-chinese-companies/
18. **[R18]** Clearstream, Investment regulation – South Korea. https://www.clearstream.com/clearstream-en/res-library/market-coverage/investment-regulation-south-korea-1283548
19. **[R19]** KED Global, "Korea to ease foreign ownership limit rules; MSCI upgrade eyed", 17-mar-2023. https://amp.kedglobal.com/newsAmp/ked202303170024
20. **[R20]** Forvis Mazars, "A guide to foreign investment in Korea". https://www.forvismazars.com/kr/en/insights/blog/korea-business-guide/a-guide-to-foreign-investment-in-korea
21. **[R21]** Korea Times, "Shinhan Asset Management, Pareto Securities fined for illegal short selling", 19-ene-2026. https://www.koreatimes.co.kr/amp/economy/policy/20260119/shinhan-asset-management-pareto-securities-fined-for-illegal-short-selling
22. **[R22]** BrokerChooser, "Interactive Brokers Opens Korean Equities on Nextrade ATS Platform", jul-2026. https://brokerchooser.com/news/interactive-brokers-opens-korean-equities-on-nextrade-ats-platform--98a3cee8
23. **[E23]** Interactive Brokers, páginas "KRX Exchange" y "Trade Korean Equities Through KRX and Nextrade". https://www.interactivebrokers.com/en/trading/krx-exchange.php ; https://www.interactivebrokers.com/en/trading/nextrade.php
24. **[R24]** Korea Times, "Korea Exchange to extend trading until 8 pm", 9-sep-2026. https://www.koreatimes.co.kr/economy/20260909/korea-exchange-to-extend-trading-until-8-pm
25. **[R25]** Korea Times, "KRX pushes for extended trading hours amid global 24-hour trading trend", 16-ene-2026; DigitalToday (12 h para fin de 2027). https://www.koreatimes.co.kr/amp/economy/20260116/krx-pushes-for-extended-trading-hours-amid-global-24-hour-trading-trend ; https://www.digitaltoday.co.kr/vn/view/108579/korea-stock-market-trading-hours-extension-korea-exchange-12-hour-trading-by-end-2027
26. **[E26]** FSC, "FSC Grants Final Approval to Nextrade for Operation of ATS Scheduled to be Launched on March 4", 5-feb-2025. https://fsc.go.kr/eng/pr010101/83967
27. **[E27]** KRX Global, "Daily Price Limits". https://global.krx.co.kr/contents/GLB/06/0602/0602010201/GLB0602010201T5.jsp
28. **[R28]** moomoo SG Help Center (tabla de tick KRX) y KRX Global. https://www.moomoo.com/sg/support/topic5_1400 ; https://global.krx.co.kr/contents/GLB/06/0602/0602020201/GLB0602020201.jsp
29. **[R29]** Shin & Kim, newsletter 2931 (reforma fiscal 2025: 0.20 % uniforme con impuesto rural), 2025. https://shinkim.com/eng/media/newsletter/2931
30. **[R30]** PwC Worldwide Tax Summaries, Republic of Korea – Withholding taxes (revisado 4-jun-2026; tabla de tratados a ene-2026). https://taxsummaries.pwc.com/republic-of-korea/corporate/withholding-taxes
31. **[R31]** Deloitte, Korea Highlights 2026. https://www.deloitte.com/content/dam/assets-shared/docs/services/tax/2026/dttl-tax-koreahighlights-2026.pdf
32. **[R32]** investingintheweb.com (países restringidos por Saxo desde jul-2024; fuente secundaria). https://investingintheweb.com/?p=56349
33. **[R33]** moomoo, "Moomoo Available Countries" (2026) y Finantres.mx. https://www.moomoo.com/us/learn/moomoo-available-countries ; https://finantres.mx/moomoo-opiniones/
34. **[E34]** HKEX, Trading Hours – Securities Market. https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/Trading-Hours/Securities-Market?sc_lang=en
35. **[E35]** HKEX, conclusiones de la consulta de minimum spreads (dic-2024) y aviso de lanzamiento de la fase 1 (21-jul-2025; vigente desde 4-ago-2025). https://www.hkex.com.hk/chi/prod/dataprod/Documents/25-07-21%20Launch%20of%20Implementation%20of%20Phase%201%20of%20Minimum%20Spreads%20Reduction_C.pdf
36. **[E36]** HKEX, circular 20260508_MO_DT_116_26 (fase 2, vigente desde 3-ago-2026), 8-may-2026; OCBC HK, aviso de la fase 2. https://www.hkex.com.hk/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2026/20260508_MO_DT_116_26?sc_lang=en ; https://www.ocbc.com.hk/iwov-resources/hk/ocbc/personal/pdf/investments/Reduction%20of%20Minimum%20Spread_Phase%202.pdf
37. **[E37]** HKEX, Fees – Securities (Hong Kong) – Trading – Transaction. https://www.hkex.com.hk/Services/Rules-and-Forms-and-Fees/Fees/Securities-(Hong-Kong)/Trading/Transaction?sc_lang=en
38. **[R38]** Tiger Brokers OpenAPI, documentación. https://docs-en.itigerup.com/
39. **[R39]** Longbridge OpenAPI, documentación. https://open.longbridge.com/docs
40. **[R40]** IBKR KB "China Connect – Restriction on Mainland Investors from Northbound Trading"; IFEC (HK), Stock Connect trading rules (may-2023). https://ibkb.interactivebrokers.com/fr/node/4592 ; https://www.ifec.org.hk/web/en/financial-products/investment/stock/stockconnect/trading-rules-and-arrangement.html
41. **[R41]** Hang Seng Bank, "Stock Connect trading rule updates" (cambios desde 6-jul-2026). https://www.hangseng.com/investment/securities-services/stock-connect/
42. **[R42]** Tiger/HKEX, "H1 2026 Stock Connect Review" (3,503 elegibles; ADT Northbound RMB 345.3 mil millones). https://www.itiger.com/news/1130097920
43. **[R43]** LegCo Research Office, "Mainland-Hong Kong Stock Connect" (cuota diaria RMB 52 mil millones desde el 1-may-2018), 29-oct-2020. https://www.legco.gov.hk/research-publications/english/2021issh04-mainland-hong-kong-stock-connect-20201029-e.pdf
44. **[R44]** IFEC, "Notes on Trading A-shares" (dividendos 10 %, ganancias exentas, margen/corto limitados), may-2023. https://www.ifec.org.hk/web/en/financial-products/investment/stock/stockconnect/trading-rules-and-arrangement.html
45. **[E45]** HKEX, Fees – Securities (Stock Connect) – Trading – Transactions (stamp duty actualizado al 28-ago-2023). https://www.hkex.com.hk/Services/Rules-and-Forms-and-Fees/Fees/Securities-(Stock-Connect)/Trading/Transactions?sc_lang=en
46. **[E46]** HKEX, circular CT13723B (reducción del stamp duty de acciones A a 0.05 %), ago-2023. https://www.hkex.com.hk/-/media/HKEX-Market/Services/Circulars-and-Notices/Participant-and-Members-Circulars/SEHK/2023/CT13723B.pdf
47. **[R47]** Artículo agregador (abr/may-2026) con gastos de MCHI 0.59 %, FXI 0.74 % y KWEB 0.70 %. Fuente de **baja calidad**: confirmar en ishares.com y kraneshares.com. EWY no se verificó.
