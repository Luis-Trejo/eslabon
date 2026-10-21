# 12 — Ecosistema de la IA cotizado en EE.UU.: capas, ETFs, aristas, series y universo

> Versión 1 · 2026-10-21 · Fase 0 (en papel). Pedido de Kike: el foco **no es Samsung**, es **el mercado**, con énfasis
> en la IA y **todas** sus ramificaciones (chips, memoria, foundries, litografía, materiales, redes, servidores,
> enfriamiento, energía, agua, data centers, construcción eléctrica, hiperescaladores, software y los "perdedores").
> Quiere un modelo propio que capture **cómo un evento en un eslabón se propaga a los demás**.
>
> Amplía [`10-fuentes-tesis-ia.md`](10-fuentes-tesis-ia.md). Ese documento ya tiene la taxonomía de eventos, las
> series de semis (TSMC mensual, Corea, SIA, capex XBRL), un grafo de ~40 nodos centrado en semis y las hipótesis
> H-IA1 a H-IA5. Aquí **no se repite eso**: se agregan las capas que faltaban (energía, red eléctrica, enfriamiento,
> agua, REITs, software), los ETFs por capa, un esquema de arista más rico, ~45 aristas semilla con documento y fecha,
> las series de demanda de energía y construcción, y el universo inicial en
> [`../universo-ia-v0.csv`](../universo-ia-v0.csv).
>
> Etiquetas: **[E]** evidencia (página oficial, EDGAR o documento del emisor leído hoy) · **[M]** marketing (página
> comercial) · **[NV]** no verificado (prensa, terceros o memoria). Todo se consultó el **2026-10-21**. No se crearon
> cuentas ni se instaló nada. Lo único descargado fue el Excel público del SIC de la BMV (una sola petición).

## 0. Resumen ejecutivo

1. **La cadena tiene 14 capas y tres "relojes".** Semis (capas 2-8) reaccionan en **días** a capex y guías. Energía,
   red eléctrica y enfriamiento (9-11) se mueven con **contratos de años** (PPAs, backlog de turbinas, subastas de
   capacidad). Agua y REITs (12-13) son lentos y van más con tasas que con titulares. Esa diferencia de reloj es el
   corazón del modelo de propagación (§A.15).
2. **Los cuellos de botella son el mejor mapa de dónde pega un evento:** CoWoS y HBM (TSM, SK hynix, MU), EUV (ASML),
   ópticos de 800G/1.6T (COHR, LITE, FN, TSEM), turbinas de gas (GEV, con backlog y reservas de **116 GW** al 2T26
   [E][60]), transformadores y switchgear (ETN, POWL), e **interconexión a la red** (PJM cerró tres subastas seguidas
   en el **tope de precio**, con faltantes de ~6.8 GW [E parcial][86-88]).
3. **Las aristas de energía con hiperescaladores son las más limpias del grafo:** casi todas tienen 8-K o comunicado
   oficial con MW, plazo y fecha (Constellation-Microsoft, Talen-Amazon, Vistra-Amazon/Meta, NextEra-Google,
   Constellation-Meta) [E][43-49]. Los contratos de cómputo (CoreWeave, Nebius, IREN, AMD-OpenAI, TeraWulf/Cipher con
   backstop de Google) también están en 8-K/6-K [E][62-71].
4. **Los 10-K casi nunca nombran al cliente >10 %:** dan "Customer A/B" y porcentajes (NVDA 22 % y 14 %; SMCI con 4
   clientes >10 %; Celestica 32/14/12 %; Credo con 2) [E][76-79]. El nombre sale de 8-K, de llamadas o de prensa. La
   arista se guarda con su documento y con `confidence` según de dónde salió el nombre.
5. **Para capital chico el universo útil es el de en medio:** 150 acciones + 34 ETFs en el CSV; **74 marcadas P1**,
   que son mid/small poco cubiertas pero con liquidez suficiente (≥10 M USD/día) en capas con cuello de botella:
   RMBS, SITM, TSEM, AMKR, ONTO, CAMT, FORM, AEIS, AXTI, AAOI, FN, CRDO, ALAB, POWL, IESC, PRIM, DY, MOD, AAON, LEU, BE,
   TLN, IREN, APLD, CIFR, WULF…
6. **SIC de México:** verifiqué el Excel oficial de la BMV (Mercado Global, 21-oct-2026) [E][1]. De 184 tickers del
   universo, **155 están listados** (uno, SKHY, por confirmar serie) y **29 no**. **No están** (entre otros): TLN, SMR, NNE, LEU, UEC, IREN, APLD, CORZ, CAMT,
   NVMI, FORM, KLIC, AEIS, AXTI, AAOI, SANM, PSTG, POWL, IESC, MYRG, NVT, MOD, SPXC, CNXC y los ETFs URNM, NUKZ, SRVR,
   AIPO y CHAT. Para operarlas desde México habría que ir por un broker de EE.UU. (Alpaca), no por el SIC.
7. **ETFs por capa como benchmark y como instrumento barato:** SMH/SOXX (semis), XSD (semis de peso igual, mide a las
   chicas), IGV (software, lado de riesgo), XLU (utilities), GRID (red), NLR/URA (nuclear y uranio), DTCR (data
   centers), PHO (agua). Todos con gasto de 0.08 a 0.69 % [E/NV][5-42].
8. **Series nuevas gratis y con fecha:** demanda horaria por región (EIA-930, ~1 h de rezago), Census C30 "Data
   center" (mensual desde 2014, sale el 1er día hábil), importaciones por HS de servidores y GPUs (Census, ~35 días),
   subastas de capacidad PJM (anual, evento con fecha), cola de grandes cargas de ERCOT (en PDFs) y EIA-860M
   (generadores planeados) [E][80-95].

---

## A. Mapa por capas

**Cómo leer las tablas.** *Tamaño*: mega (>200 mil M USD), large (10-200 mil M), mid (2-10 mil M), small (<2 mil M).
*Liquidez*: volumen medio diario aproximado en USD, por rango (`>1000M`, `200-1000M`, `50-200M`, `10-50M`, `<10M`).
**El tamaño y la liquidez salen de memoria y del orden de magnitud de 2025-2026 [NV]**: hay que recalcularlos con
barras diarias de Alpaca (promedio de 20 días de precio × volumen) antes de usarlos. *Cobertura*: "baja" quiere decir
pocos analistas, que es justo donde la literatura dice que la información tarda más en llegar (Menzly-Ozbas, Hou; ver
`10` §C). *SIC*: Sí/No según el Excel oficial de la BMV [E][1].

### A.1 Hiperescaladores, nube y "neoclouds"

El origen de la demanda: el capex de estos cinco es la variable ancla. Las neoclouds y las exmineras son **seguidores
apalancados** del mismo capex, con contratos multi-año en 8-K.

| Ticker | Qué hace en la cadena | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| MSFT | Azure; compra GPU, contrata neoclouds (Nebius, IREN, CoreWeave), PPA nuclear (Crane) | mega | >1000M | alta | Sí |
| AMZN | AWS y chip propio Trainium; PPAs con Talen y Vistra; invierte en X-energy y Anthropic | mega | >1000M | alta | Sí |
| GOOGL | GCP y TPU (diseñada con AVGO); Kairos, NextEra, Elementl; backstop de TeraWulf y Cipher | mega | >1000M | alta | Sí |
| META | El capex más agresivo relativo a ingresos; PPAs Constellation y Vistra; Oklo; CoreWeave | mega | >1000M | alta | Sí |
| ORCL | OCI y Stargate con OpenAI; RPO gigante; Bloom como generación en sitio | mega | >1000M | alta | Sí |
| CRWV | Neocloud; clientes Microsoft, OpenAI y Meta (8-K) | large | >1000M | media | Sí |
| NBIS | Neocloud; contrato de 17.4 mil M USD con Microsoft | large | 200-1000M | media | Sí |
| IREN | Exminera convertida en nube de GPU; contrato de 9.7 mil M con Microsoft | large | 200-1000M | baja | **No** |
| APLD | Campus HPC arrendados a neoclouds | mid | 200-1000M | baja | **No** |
| CIFR, WULF | Exmineras con leases a Fluidstack respaldados por Google (warrants) | mid | 200-1000M | baja | Sí |
| CORZ, GLXY | Hospedaje de GPU para CoreWeave | mid | 50-200M | baja | No / Sí |

### A.2 Diseñadores de chips y aceleradores

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| NVDA | GPU y sistemas completos (NVLink, redes); el nodo ancla del grafo | mega | >1000M | máxima | Sí |
| AMD | GPU Instinct; acuerdo de 6 GW con OpenAI más warrant | mega | >1000M | alta | Sí |
| AVGO | ASICs a la medida (TPU de Google, OpenAI) y switches Ethernet | mega | >1000M | alta | Sí |
| MRVL | ASICs a la medida y DSP para ópticos | large | >1000M | alta | Sí |
| ARM | IP de CPU para Grace, Graviton y Axion | large | 200-1000M | alta | Sí |
| MPWR | Módulos de potencia que alimentan GPUs | large | 200-1000M | media | Sí |
| SNPS, CDNS | Software de diseño de chips (EDA) | large | 200-1000M | alta | Sí |
| QCOM | Entrando a data center; casi todo es móvil | large | 200-1000M | alta | Sí |
| RMBS | Chips de interfaz de memoria para servidores | mid | 50-200M | **baja** | Sí |
| SITM | Relojes MEMS para servidores y ópticos | mid | 50-200M | **baja** | Sí |
| NVTS | GaN/SiC para la arquitectura de 800 V DC en racks; especulativa | small | 50-200M | baja | Sí |

### A.3 Memoria y almacenamiento

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| MU | HBM, DRAM y NAND; el único productor de DRAM con sede en EE.UU. | mega | >1000M | alta | Sí |
| SKHY | ADR de SK hynix (desde jul-2026, ver `10` §A.5); líder en HBM | mega | por confirmar | alta | Sí (confirmar serie) |
| SNDK | NAND y SSD empresarial (spin-off de WDC) | large | >1000M | media | Sí |
| WDC, STX | Discos duros nearline: los data centers de IA guardan todo en HDD | large | 200-1000M | media | Sí |
| SIMO | Controladores de SSD (ADR de Taiwán) | small | 10-50M | **baja** | Sí |

Samsung no cotiza en EE.UU.: su señal entra como evento (guía preliminar, `10` §A.5) y vía EWY.

### A.4 Foundries y empaquetado (OSAT)

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| TSM | Foundry líder y CoWoS: el cuello de botella del empaquetado | mega | >1000M | máxima | Sí |
| INTC | Foundry 18A/14A; NVIDIA invirtió 5 mil M USD (cerró 29-dic-2025) [E][69] | large | >1000M | alta | Sí |
| ASX | ASE, el OSAT más grande; reporta ventas mensuales en Taiwán | large | 50-200M | media | Sí |
| AMKR | OSAT; planta de empaquetado avanzado en Arizona | mid | 50-200M | media | Sí |
| TSEM | Fotónica de silicio para transceptores de 800G/1.6T | mid | 50-200M | **baja** | Sí |
| GFS, UMC | Nodos maduros (analógico, potencia, RF) | large | 10-200M | media | Sí |

### A.5 Equipo de semiconductores y litografía

ASML tiene el monopolio de EUV. Su capacidad de producción de escáneres y la lista de clientes que los reciben son una
restricción física para todo el sistema: si TSMC/Samsung/Intel no reciben EUV, no hay nodos nuevos. La cifra exacta de
capacidad anual (escáneres EUV y High-NA por año) se toma del reporte anual 20-F y de los Investor Days de ASML [NV:
no la verifiqué hoy]. **Evento con fecha:** los resultados trimestrales de ASML (6-K) con *bookings*, que salen antes
que los de AMAT/LRCX/KLAC y suelen moverlos el mismo día.

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| ASML | Litografía EUV/DUV | mega | >1000M | máxima | Sí |
| AMAT, LRCX | Depósito y grabado; mucha venta a China | large | >1000M | alta | Sí |
| KLAC | Inspección y metrología | large | 200-1000M | alta | Sí |
| TER | Pruebas de GPU y HBM | large | 200-1000M | media | Sí |
| ONTO | Inspección de empaquetado avanzado | mid | 50-200M | media | Sí |
| CAMT | Inspección de HBM/CoWoS (Israel) | mid | 50-200M | **baja** | **No** |
| FORM | Probe cards para HBM | mid | 10-50M | **baja** | **No** |
| AEIS | Fuentes de poder para equipo y data centers | mid | 10-50M | **baja** | **No** |
| NVMI | Metrología (Israel) | mid | 10-50M | baja | **No** |
| MKSI | Láser, vacío y químicos para fabs | mid | 50-200M | media | Sí |
| ACMR, KLIC | Limpieza de obleas (mucha China); bonding/TCB | small | 10-50M | baja | Sí / No |

### A.6 Materiales, gases y minerales

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| ENTG | Filtración, químicos y consumibles de fab | large | 50-200M | media | Sí |
| LIN, APD | Gases industriales para fabs (neón, nitrógeno, hidrógeno) | mega/large | 200-1000M | alta | Sí |
| AXTI | Sustratos de InP para láseres ópticos; depende de permisos de exportación de China | small | 10-50M | **baja** | **No** |
| FCX, SCCO | Cobre: transmisión, transformadores, cableado de data centers | large | 50->1000M | alta | Sí |
| MP | Tierras raras e imanes (motores, defensa) | mid | 200-1000M | media | Sí |

### A.7 Redes, ópticos e interconexión

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| ANET | Switches Ethernet para clusters de IA | large | >1000M | alta | Sí |
| COHR | Transceptores 800G/1.6T y láseres | large | 200-1000M | media | Sí |
| LITE | Láseres EML y óptica co-empaquetada (CPO) | large | 200-1000M | media | Sí |
| CRDO | Cables AEC y DSP; dos clientes >10 % [E][78] | large | 200-1000M | media | Sí |
| ALAB | Retimers PCIe/CXL y switches; muy concentrada en un cliente [NV][80b] | large | 200-1000M | media | Sí |
| CIEN | Óptica coherente entre data centers (DCI) | large | 200-1000M | media | Sí |
| GLW | Fibra óptica | large | 200-1000M | media | Sí |
| FN | Manufactura óptica por contrato | large | 200-1000M | baja | Sí |
| APH | Conectores y cable de cobre dentro del rack | mega | >1000M | alta | Sí |
| AAOI | Transceptores; muy volátil | small | 200-1000M | **baja** | **No** |
| CSCO | Redes; la IA pesa menos en proporción | mega | >1000M | alta | Sí |

### A.8 Servidores, ODMs y almacenamiento

Hon Hai, Quanta y Wiwynn (los ODMs grandes) cotizan en Taiwán: su señal llega por las ventas mensuales de TWSE (`10`
§B) y por EWT.

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| SMCI | Servidores de GPU; 4 clientes >10 % y un proveedor con 64.4 % de las compras [E][77] | large | >1000M | media | Sí |
| DELL | Servidores de IA; proveedor de IREN por ~5.8 mil M [E][67] | large | >1000M | alta | Sí |
| HPE | Servidores y redes (Juniper) | large | 200-1000M | alta | Sí |
| CLS | ODM; tres clientes con 32/14/12 % [E parcial][79] | large | 200-1000M | media | Sí |
| FLEX, JBL | Manufactura por contrato; energía y enfriamiento de rack | large | 200-1000M | media | Sí |
| SANM | Manufactura de racks | mid | 50-200M | baja | **No** |
| PSTG, NTAP | Almacenamiento empresarial | large | 200-1000M | alta | No / Sí |

### A.9 Energía: generación, nuclear, gas, uranio, almacenamiento

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| CEG | Mayor flota nuclear; PPAs Microsoft y Meta; compró Calpine | large | >1000M | alta | Sí |
| VST | Nuclear y gas en Texas/PJM; PPAs Amazon (1.2 GW) y Meta (2.6 GW) | large | >1000M | alta | Sí |
| TLN | Susquehanna; PPA de 1.92 GW con Amazon | large | 200-1000M | media | **No** |
| GEV | Turbinas de gas, red y eólica; backlog y reservas de 116 GW | mega | >1000M | alta | Sí |
| NRG | Gas en Texas; compra de activos de LS Power | large | 200-1000M | media | Sí |
| NEE | Renovables más el reinicio de Duane Arnold para Google | mega | >1000M | alta | Sí |
| BE | Celdas de combustible SOFC detrás del medidor | large | >1000M | media | Sí |
| OKLO | SMR sin ingresos; acuerdo de 1.2 GW con Meta | large | >1000M | baja | Sí |
| SMR | SMR (NuScale) | mid | 200-1000M | baja | **No** |
| CCJ | Uranio; dueño de parte de Westinghouse | large | 200-1000M | alta | Sí |
| LEU | Enriquecimiento de uranio y HALEU | mid | 200-1000M | baja | **No** |
| BWXT | Combustible y componentes nucleares | large | 200-1000M | media | Sí |
| D, AEP, SO, DUK, ETR, PEG | Utilities reguladas con grandes cargas (Virginia, Ohio, Georgia, Carolinas, Luisiana, NJ) | large | 200-1000M | alta | Sí |
| EQT, WMB | Gas y ductos para generación en sitio | large | 200-1000M | alta | Sí |
| FLNC | Almacenamiento en baterías | mid | 50-200M | media | Sí |
| NNE, UEC | Microreactores; uranio en EE.UU. | small/mid | 50-1000M | baja | **No** |

### A.10 Red eléctrica, transmisión, equipo eléctrico y construcción eléctrica

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| ETN | UPS, switchgear y distribución dentro del data center | large | >1000M | alta | Sí |
| PWR | Construcción de transmisión y subestaciones | large | 200-1000M | alta | Sí |
| FIX, EME | Contratistas mecánico-eléctricos; los data centers son su segmento que más crece | large | 200-1000M | media | Sí |
| MTZ, PRIM | Infraestructura eléctrica y renovables | large/mid | 50-1000M | media | Sí |
| DY | Fibra hacia y entre data centers | mid | 50-200M | media | Sí |
| CAT, CMI, GNRC | Generadores de respaldo y turbinas pequeñas | mega-mid | 200->1000M | alta | Sí |
| HUBB | Equipo para redes de utilities | large | 200-1000M | media | Sí |
| POWL | Switchgear a la medida | small | 10-50M | **baja** | **No** |
| IESC | Instalación eléctrica en data centers | mid | 10-50M | **baja** | **No** |
| NVT | Gabinetes y enfriamiento líquido | large | 200-1000M | media | **No** |
| MYRG, AMSC | Construcción de transmisión; equipo de red | small/mid | 10-200M | baja | No / Sí |

ABB, Schneider, Siemens Energy, Hitachi y Mitsubishi Heavy no cotizan en EE.UU. como acciones ordinarias: entran vía
GRID (ABB y Schneider pesan ~7 % cada una [E][16]).

### A.11 Enfriamiento y HVAC

| Ticker | Qué hace | Tamaño | Liquidez | Cobertura | SIC |
|---|---|---|---|---|---|
| VRT | Energía y enfriamiento (CDUs, enfriamiento líquido) para data center | large | >1000M | alta | Sí |
| TT, JCI | Chillers y control de edificios | large | 200-1000M | alta | Sí |
| MOD | Enfriamiento de data center | mid | 200-1000M | baja | **No** |
| AAON | HVAC y enfriamiento líquido | mid | 50-200M | **baja** | Sí |
| CARR | HVAC; la IA pesa poco en proporción | large | 200-1000M | alta | Sí |
| SPXC | Torres de enfriamiento y HVAC | mid | 50-200M | baja | **No** |

### A.12 Agua

El agua es una restricción local (permisos, enfriamiento evaporativo), no un cuello de botella de mercado. Señal
débil a días; queda como capa de contexto.

| Ticker | Qué hace | Tamaño | Liquidez | SIC |
|---|---|---|---|---|
| XYL | Bombas, tratamiento y medición | large | 200-1000M | Sí |
| ECL | Tratamiento del agua de enfriamiento (Nalco) | large | 200-1000M | Sí |
| AWK, WTRG | Utilities de agua reguladas | large/mid | 50-1000M | Sí |
| VLTO, WTS | Calidad de agua, válvulas y control | large/mid | 50-200M | Sí |

### A.13 REITs de data centers y bienes raíces

| Ticker | Qué hace | Tamaño | Liquidez | SIC |
|---|---|---|---|---|
| EQIX | Colocación e interconexión | large | >1000M | Sí |
| DLR | Hiperescala y colocación | large | 200-1000M | Sí |
| IRM | Data centers dentro de un REIT de archivo | large | 200-1000M | Sí |
| AMT | CoreSite dentro de un REIT de torres | large | 200-1000M | Sí |

Los REITs reaccionan más a tasas que a titulares de IA. Su señal útil es el *leasing* trimestral (MW firmados), que
sale en el 8-K de resultados.

### A.14 Software / IA aplicada y "perdedores" de la IA

| Ticker | Papel | Tamaño | Liquidez | SIC |
|---|---|---|---|---|
| PLTR | IA aplicada; valuación extrema | mega | >1000M | Sí |
| NOW, SNOW, DDOG, MDB | Software empresarial y datos que monetizan IA | large/mid | 200->1000M | Sí |
| AI, SOUN | IA "pura" chica y especulativa | small | 50-1000M | Sí |
| **Perdedores:** ADBE, CRM | SaaS por asiento amenazado por agentes y generación | large | >1000M | Sí |
| ACN, IT, EPAM | Consultoría, investigación y servicios de TI sustituibles | large/mid | 50-1000M | Sí |
| CNXC, UPWK, FVRR, CHGG | Call centers, freelance y educación: los casos clásicos | small | <10-50M | CNXC No; resto Sí |

Para el modelo, los perdedores son la **cara inversa** de un evento: un lanzamiento de modelo (`MODEL_RELEASE`) debería
ser positivo para L1-L11 y negativo para L14b. IGV sirve como benchmark del lado de riesgo.

### A.15 Cómo se propaga un evento: el modelo de transmisión entre capas

Esta es la parte que Kike pidió como "modelo propio". La propuesta es un **grafo con capas y relojes**, no una matriz
plana:

| Evento en… | Llega a… | Canal | Reloj esperado | Señal que lo confirma después |
|---|---|---|---|---|
| L1 capex sube (guía en la llamada) | L2 NVDA/AVGO/AMD, L7 ANET/COHR, L8 SMCI/DELL | Pedidos de GPU, redes y servidores | **Mismo día a 5 días** | Ventas mensuales TSMC/ODMs; importaciones HS 847150 |
| L1 capex sube | L3 memoria, L4 TSM/OSAT | HBM y CoWoS por GPU | Días; los rezagados en semanas | Exportaciones de Corea (10/20 días) |
| L2/L4 capacidad (CoWoS, HBM) | L5 equipo (ASML, LRCX, KLAC, ONTO, CAMT) | Capex de los fabricantes de chips | Semanas a trimestres | Bookings de ASML (6-K); capex de TSM |
| L1 capex / nuevos campus | L9 energía (CEG, VST, TLN, GEV, BE) | PPAs, turbinas, generación en sitio | **Meses a años** (pero el precio reacciona en días) | Subastas PJM, cola ERCOT, EIA-860M, demanda EIA-930 |
| L9/L10 escasez de red | L10 PWR/ETN/POWL, L6 cobre | Transmisión, transformadores, switchgear | Trimestres | PPI de transformadores, Census C30, backlog en 10-Q |
| Campus nuevos | L11 VRT/TT/MOD, L12 XYL/ECL, L13 DLR/EQIX | Enfriamiento, agua, renta | Trimestres | C30 "Data center"; leasing de REITs |
| `MODEL_RELEASE` eficiente (tipo DeepSeek) | **Negativo** para L2-L11; **mixto** para L14 | "Se necesita menos cómputo y energía" | Mismo día | Reversión o no en 5-20 días |
| `EXPORT_CONTROL` | L2 NVDA/AMD, L5 AMAT/LRCX/ACMR (China), L6 AXTI (represalia) | Ventas a China | Mismo día | 8-K del afectado |
| Tasas (FOMC) | L9 utilities, L13 REITs, L1 neoclouds apalancadas | Costo de capital | Mismo día | — |

**Ejemplo que el modelo debe reproducir:** el 27-ene-2025 (DeepSeek), las caídas más fuertes no fueron solo de NVDA:
las de energía nuclear y gas (CEG, VST, TLN) y las de enfriamiento/eléctricas (VRT, ETN, GEV) cayeron igual o más
[NV, de memoria: cifras a verificar con barras de Alpaca]. Es la prueba de que el mercado ya trata a la energía como
parte de la cadena de la IA y de que el evento viaja **hacia abajo** del grafo el mismo día.

**Hipótesis nueva que sale de aquí (para pre-registrar si Kike la aprueba):**

- **H-IA6 — Relojes distintos.** Ante un evento de L1 (`CAPEX_GUIDE`) o de L2 (resultados de NVDA), la reacción de los
  nodos chicos de L9-L11 (OKLO, BE, POWL, IESC, MOD, AAON, LEU) **tarda más días** que la de L2-L8, porque tienen menos
  cobertura y los analistas que los siguen son de energía/industriales, no de tecnología. *Señal:* sorpresa del
  evento ancla. *Horizonte:* CAR días +1…+10. *Muerte:* si el CAR +1…+10 de L9-L11 no es distinto de cero (|t| < 2)
  después de controlar por XLU/GRID y el retorno del día 0, o si el efecto se va al controlar por SMH rezagado.

---

## B. ETFs temáticos por capa

Datos del 2026-10-20 salvo que se diga otra cosa. Holdings = los 5 principales con su peso. El volumen medio de 30
días solo lo publican iShares y First Trust; el resto es volumen de una sesión o no se encontró [E/NV][5-42].

| Capa | Ticker | Nombre | Gasto % | AUM | Top holdings (peso %) | Volumen | SIC | Etiqueta |
|---|---|---|---|---|---|---|---|---|
| Semis | **SMH** | VanEck Semiconductor | 0.35 | 65.6 mil M | NVDA 20.4, TSM 9.6, AVGO 5.5, AMD 5.4, TXN 5.0 | ~7.7 M acc. (1 día) | Sí | NV [6] |
| Semis | **SOXX** | iShares Semiconductor | 0.33 | 42.0 mil M | AMD 9.2, INTC 8.3, NVDA 8.0, MU 7.6, AVGO 7.3 | 7.74 M acc. (30 d) | Sí | E [5] |
| Semis | SOXQ | Invesco PHLX Semiconductor | **0.19** | 2.84 mil M | NVDA 12.0, AVGO 9.2, MU 7.7, AMD 4.7, MRVL 4.6 | ~0.9 M (1 día) | Sí | NV [9] |
| Semis | PSI | Invesco Semiconductors | 0.55 | 2.56 mil M | AMD 6.0, TXN 5.7, ADI 5.7, INTC 5.6, MU 5.2 | ~0.26 M (1 día) | Sí | NV [8] |
| Semis chicas | **XSD** | SPDR S&P Semiconductor (peso igual) | 0.35 | 2.49 mil M | SYNA 3.3, ADI 2.9, PI 2.9, ON 2.8, NXPI 2.8 | n/d | Sí | E [7] |
| Tecnología | XLK | Technology Select Sector SPDR | 0.08 | 122.3 mil M | NVDA 15.5, AAPL 14.6, MSFT 11.7, AVGO 4.7, AMD 4.7 | alta | Sí | E [33] |
| Software / riesgo | **IGV** | iShares Expanded Tech-Software | 0.38 | 14.2 mil M | PLTR 9.4, MSFT 8.9, PANW 8.5, CRWD 7.7, ORCL 6.6 | 7.40 M (30 d) | Sí | E/NV [34] |
| Software | WCLD | WisdomTree Cloud Computing (peso igual) | 0.45 | 296 M | ~2 % c/u | n/d | Sí | NV [35] |
| IA amplio | AIQ | Global X AI & Technology | 0.68 | 10.1 mil M | PLTR 4.3, MSFT 3.9, SPCX 3.5, TSLA 3.3, META 3.2 | n/d | Sí | E [18] |
| IA infra | ARTY | iShares Future AI & Tech | 0.47 | 3.81 mil M | AMD 5.4, MRVL 5.2, NVDA 4.7, TSM 4.6, AVGO 4.5 | 0.49 M (30 d) | Sí | E [23] |
| IA | CHAT | Roundhill Generative AI & Tech | 0.75 | 1.91 mil M | NVDA 6.9, GOOGL 5.5, SK hynix 4.2, MSFT 3.8, ASML 3.4 | n/d | **No** | E [21] |
| IA | IGPT | Invesco AI & Next Gen Software | 0.57 | 1.35 mil M | META 9.0, AMD 8.9, GOOGL 8.5, NVDA 8.3, MU 7.7 | n/d | Sí | E [22] |
| Robótica | BOTZ / ROBO | Global X Robotics & AI / ROBO Global | 0.68 / 0.95 | 3.16 / 2.02 mil M | ISRG, Keyence, Fanuc, NVDA, ABB | n/d | Sí / NV | E [19][20] |
| Utilities | **XLU** | Utilities Select Sector SPDR | **0.08** | 24.1 mil M | NEE 12.5, SO 7.9, DUK 7.2, CEG 6.5, AEP 5.3 | ~4.8 M (1 día) | Sí | E [14] |
| Utilities | VPU | Vanguard Utilities | 0.09 | 8.7 mil M | NEE 11.6, SO 6.9, DUK 6.3, CEG 4.9, AEP 4.7 | n/d | Sí | E (jun-2026) [15] |
| Red eléctrica | **GRID** | First Trust Clean Edge Smart Grid | 0.56 | 11.4 mil M | JCI 8.8, PWR 8.3, ETN 8.0, ABB 7.5, Schneider 6.8 | 0.52 M (30 d) | Sí | E [16] |
| Energía para IA | **AIPO** | Defiance AI & Power Infrastructure (jul-2025) | 0.69 | 839 M | PWR 8.7, GEV 8.6, ETN 8.4, VRT 6.0, BE 4.8 | n/d | **No** | E [38] |
| Electrificación | POWR | iShares U.S. Power Infrastructure (ex-FILL) | 0.39 | 438 M | PWR 6.2, GEV 6.0, NEE 5.9, ETN 5.9, EQT 4.9 | 0.20 M (30 d) | Sí | E/NV [36] |
| Electrificación | ZAP / ELFY | Global X U.S. Electrification / ALPS Electrification | 0.50 | 442 / 184 M | BE, AME, ED, D, PWR / ~1 % c/u | n/d | Sí / NV | E [37][39] |
| Infraestructura | PAVE | Global X U.S. Infrastructure Dev. | 0.47 | 13.6 mil M | FAST, EMR, NUE, DE, TT (~3.5 c/u) | n/d | Sí | E [17] |
| Nuclear | **NLR** | VanEck Uranium & Nuclear | 0.52 | 3.20 mil M | CEG 9.3, PEG 8.8, CCJ 8.4, Fortum 7.6, BWXT 6.8 | ~0.45 M (1 día) | Sí | NV [12] |
| Nuclear | NUKZ / RCTR / URAN | Range / First Trust / Themes | 0.85 / 0.70 / 0.35 | 643 / 30 / 23 M | CCJ, TLN, GEV, VST, DUK… | muy bajo | No / NV / NV | NV/E [13][41][42] |
| Uranio | **URA** | Global X Uranium | 0.69 | 4.92 mil M | CCJ 23.3, Sprott Phys. U 7.9, NXE 6.3, OKLO 4.8, KAP 4.8 | n/d | Sí | E [10] |
| Uranio | URNM | Sprott Uranium Miners | 0.75 | 1.70 mil M | CCJ 21.1, U.UN 17.1, NXE 13.3, CGN 5.1, KAP 5.0 | ~0.46 M (1 día) | **No** | NV [11] |
| Data centers | **DTCR** | Global X Data Center & Digital Infra (ex-VPN) | 0.50 | 1.95 mil M | AMT 14.3, DLR 13.0, EQIX 12.7, CCI 10.0, SBAC 4.8 | n/d | Sí | E [25] |
| Data centers | SRVR | Pacer Data & Infrastructure RE | 0.49 | ~0.3 mil M (en conflicto) | AMT 17.0, EQIX 15.5, DLR 15.1, CCI 5.3, SBAC 4.9 | n/d | **No** | NV [24] |
| Cadena DC | RACK | VanEck Data Center Supply Chain (jun-2026) | 0.50 | 69 M | APH, NVDA, ETN, AVGO, CEG (~4.7 c/u) | muy bajo | Sí | NV [40] |
| Agua | **PHO** | Invesco Water Resources | 0.59 | 1.95 mil M | ECL 8.2, FERG 8.2, WAT 7.3, IDXX 7.1, ROP 6.7 | n/d | Sí | NV [26] |
| Agua | FIW / CGW | First Trust Water / Invesco S&P Global Water | 0.50 / 0.58 | 1.75 / 1.04 mil M | A, WAT, VLTO, ECL / AWK, XYL, VLTO | n/d | Sí | E/NV [27][28] |
| Cobre | COPX | Global X Copper Miners | 0.65 | 6.75 mil M | TECK, SCCO, HBM, BHP, FCX (~5.5 c/u) | n/d | Sí | E [32] |
| Renovables | ICLN / TAN | iShares Global Clean Energy / Invesco Solar | 0.38 / 0.70 | 2.07 mil M / 881 M | FSLR, NXT, BE, IBE / NXT, FSLR, ENLT | 5.75 M (30 d) / n/d | Sí | E/NV [29][30] |
| Baterías | LIT | Global X Lithium & Battery Tech | 0.75 | 1.30 mil M | RIO 22.8, Panasonic, Samsung SDI, Naura, TDK | n/d | NV | E [31] |

**Benchmark por capa (para calcular retornos anormales en el modelo):**

| Capa | Benchmark principal | Alterno / de "chicas" |
|---|---|---|
| L1 nube | QQQ | AIQ |
| L2-L5, L7 semis y redes | SMH | XSD (peso igual) para nodos mid/small |
| L3 memoria | SMH | EWY |
| L4 foundry/ODM Taiwán | SMH | EWT |
| L8 servidores | SMH | XLK |
| L9 energía (merchant/nuclear) | XLU | NLR; URA para uranio |
| L10 red y construcción eléctrica | GRID | AIPO (no está en SIC) |
| L11 enfriamiento | GRID | PAVE |
| L12 agua | PHO | XLU |
| L13 REITs | DTCR | — |
| L14 software y perdedores | IGV | — |

**Para capital chico (5-20 mil MXN):** un ETF de capa da la exposición sin riesgo de un solo nombre. Opciones con buen
gasto y liquidez: SMH/SOXX (semis), XLU (0.08 %), GRID, NLR, IGV. AIPO es la exposición más pura a "energía para IA"
pero no está en el SIC.

---

## C. Relaciones (aristas del grafo)

### C.1 De dónde salen las aristas, gratis y con fecha

| Fuente | Qué da | Cómo | Calidad del nombre | Fecha |
|---|---|---|---|---|
| **8-K Item 1.01** (*material definitive agreement*) y 8.01/7.01 | Contratos grandes con monto, MW y plazo | EDGAR EFTS por CIK + `forms=8-K` | Alta cuando nombra; a veces lo esconde ("large investment-grade company" en el de Vistra-Amazon) | `acceptanceDateTime` |
| **6-K** (extranjeros: NBIS, TSM, ASML, SKHY) | Igual que el 8-K | EDGAR | Alta | `acceptanceDateTime` |
| **10-K / 10-Q** "Concentration of credit risk" y "major customers" | % de ingresos por cliente >10 % (ASC 280), concentración de proveedores | Texto + XBRL `ConcentrationRiskPercentage1` con `MajorCustomersAxis` (dimensional: hay que leer el XBRL del filing, la API `companyconcept` no trae dimensiones) | **Baja**: casi siempre "Customer A/B" | `filed` |
| **10-K posterior que identifica** | A veces el siguiente 10-K nombra lo que el 8-K escondió (Vistra FY25 nombra a AWS) [E][47] | Leer el siguiente 10-K | Alta | `filed` del 10-K, no del 8-K |
| **EX-99.1** de resultados y transcripciones | Menciones de clientes, pedidos, capex | 8-K 2.02 | Media | `acceptanceDateTime` |
| **Comunicados oficiales** (IR de la empresa, blog.google, openai.com, anthropic.com) | Alianzas sin 8-K | Lectura manual de la fuente original | Alta | Fecha del comunicado |
| **Holdings de ETFs** | Arista `etf_member` con peso | Archivo de holdings diario del emisor | Exacto | Fecha del archivo |
| **Prensa (Benzinga vía Alpaca)** | Rumores y reportes (p.ej. el contrato Oracle-OpenAI de 300 mil M) | API de noticias | Variable | `created_at` |

**Consultas EFTS de ejemplo** (JSON gratis, `User-Agent` con nombre y correo, ≤ 10 req/s) [E][96]:
- PPAs con data centers en 8-K 2025-2026 (80 resultados, sobre todo exmineras):
  `https://efts.sec.gov/LATEST/search-index?q=%22power%20purchase%20agreement%22%20%22data%20center%22&forms=8-K&dateRange=custom&startdt=2025-01-01&enddt=2026-10-20`
- Backstops de Google vía Fluidstack:
  `https://efts.sec.gov/LATEST/search-index?q=%22Fluidstack%22%20%22Google%22%20%22warrant%22&forms=8-K&dateRange=custom&startdt=2025-08-01&enddt=2026-10-20`
- Concentración de clientes en 10-K: `…?q=%22accounted%20for%20more%20than%2010%25%22%20%22hyperscale%22&forms=10-K`
  (agregar `&ciks=0001045810` para una sola empresa).
- Frases que conviene vigilar: `"large, investment grade company"`, `"backstop"`, `"take-or-pay"`,
  `"behind-the-meter"`, `"remaining performance obligations"`, `"Entry into a Material Definitive Agreement"`.

### C.2 Esquema de arista propuesto (reemplaza el `chain_edge` de `10` §D.2)

```
chain_edge(
  edge_id,
  src_node, dst_node,            -- dirección = sentido del flujo de dinero: src VENDE a dst
  rel_type ∈ {cliente, proveedor, competidor, insumo, energia, financiamiento,
              inversion, arrendamiento, etf_member, co_cobertura},
  intensidad_valor,              -- número: % de ingresos, MW, USD, peso en ETF
  intensidad_unidad ∈ {pct_ingresos_src, pct_compras_dst, MW, USD, pct_etf, cualitativa},
  intensidad_norm,               -- 0-1, para propagar (ver regla abajo)
  plazo_inicio, plazo_fin,       -- vigencia económica del contrato (p.ej. PPA 2028-2048)
  evidence_doc_id → kn_documents,-- 8-K, 10-K, comunicado; sin documento no hay arista
  source ∈ {8k_101, 6k, 10k_concentration, xbrl_dim, comunicado, earnings_call, prensa, manual},
  confidence ∈ {alta (doc oficial con nombre), media (doc oficial sin nombre + nombre de prensa), baja (solo prensa)},
  valid_from,                    -- cuándo empezó a ser cierto (firma del contrato)
  valid_to,                      -- cuándo dejó de serlo (rescisión, fin, otra fuente lo contradice)
  published_at,                  -- cuándo se SUPO (acceptanceDateTime / fecha del comunicado)
  ingested_at,
  supersedes_edge_id             -- p.ej. Talen-Amazon jun-2025 reemplaza a mar-2024
)
```

Reglas:
1. **Propagar solo con aristas cuyo `published_at` ≤ fecha del evento** (point-in-time; regla 1 de `FUNCIONAL` §6.2).
2. `intensidad_norm`: para `cliente`/`proveedor` = % de ingresos del lado chico (lo que le importa a la acción que se
   mueve); para `energia` = MW del contrato / capacidad total del generador; para `etf_member` = peso. Si solo hay
   texto, 0.1 (débil) / 0.3 (relevante) / 0.6 (dominante), elegido a mano y marcado `cualitativa`.
3. Las aristas `competidor` y `co_cobertura` no son dirigidas: se guardan dos filas.
4. Nunca se edita: un contrato ampliado es una fila nueva con `supersedes_edge_id`.

### C.3 Aristas semilla con documento y fecha (~45)

El sentido es **quien vende → quien compra**. **E** = 8-K/6-K/comunicado oficial; † = documento leído completo;
**NV** = prensa o memoria.

| # | Origen → Destino | Tipo | Qué es | Anuncio | Fuente | Etiq. |
|---|---|---|---|---|---|---|
| 1 | CEG → MSFT | energía | PPA 20 años, reinicio de TMI-1 (Crane), ~835 MW, ~2028 | 2024-09-20 | [43] | E |
| 2 | TLN → AMZN | venta de activo/energía | Campus Cumulus (960 MW) en Susquehanna por 650 M USD | 2024-03-04 | [44] | NV |
| 3 | TLN → AMZN | energía | PPA ampliado 1,920 MW hasta 2042; front-of-meter | 2025-06-11 | [45] | E |
| 4 | CEG → META | energía | VPPA 20 años, Clinton 1,121 MW, desde jun-2027 | 2025-06-03 | [46] | E |
| 5 | VST → AMZN | energía | PPA 20 años, 1,200 MW de Comanche Peak; el 8-K lo esconde, el 10-K FY25 lo nombra | 2025-09-29 | [47] † | E |
| 6 | VST → META | energía | 2 PPAs de 20 años, 2,609 MW (2,176 operativos + 433 de uprates) | 2026-01-09 | [48] † | E |
| 7 | OKLO → META | energía/financiamiento | Campus 1.2 GW en Ohio, Meta prepaga | 2026-01-09 | [49] | NV |
| 8 | TerraPower → META | energía | Hasta 8 Natrium, ~2.8 GW | 2026-01-09 | [50] | NV |
| 9 | Kairos → GOOGL | energía | Marco de 500 MW de SMR al 2035 | 2024-10-14 | memoria | NV |
| 10 | Kairos → TVA → GOOGL | energía | Hermes 2, hasta 50 MW ~2030 | 2025-08-18 | [51] | NV |
| 11 | NEE → GOOGL | energía | PPA 25 años, reinicio de Duane Arnold (~615 MW) ~2029 | 2025-10-27 | [52] | E |
| 12 | GOOGL → Elementl | inversión | Capital para 3 sitios nucleares ≥600 MW | 2025-05-07 | [53] | E |
| 13 | AMZN → X-energy | inversión | Ronda de ~500 M USD; >5 GW a 2039 | 2024-10-16 | [54] | NV |
| 14 | Energy Northwest → AMZN | energía | 4 Xe-100, 320-960 MW | 2024-10-16 | [54] | NV |
| 15 | D → AMZN | energía (MOU) | SMR de ~300 MW en North Anna | 2024-10-16 | [54] | NV |
| 16 | Brookfield (BEP) → MSFT | energía | Marco de 10.5 GW renovables 2026-2030 | 2024-05 | memoria | NV |
| 17 | Brookfield (BEP) → GOOGL | energía | Hasta 3 GW hidro | 2025-07 | memoria | NV |
| 18 | GOOGL → Intersect Power | adquisición | 4.75 mil M USD | 2025-12-22 | [55] | NV |
| 19 | CEG ↔ Calpine | fusión | ~26.6 mil M con deuda; cerró 2026-01-07 | 2025-01 / 2026-01-07 | [56] | E |
| 20 | NRG ↔ LS Power | adquisición | ~12 mil M USD, 13 GW de gas | 2025-05 | [57] | NV |
| 21 | GEV + Kiewit → NRG | proveedor | 5.4 GW de ciclos combinados al 2032 | 2025 | [58] | NV |
| 22 | GEV → clientes de gas | proveedor | Backlog + reservas 116 GW (53 firme + 63 reservas) al 2T26 | 2026-07-22 | [60] | E |
| 23 | BE → ORCL | proveedor | 1.2 GW en firme, ampliable a 2.8 GW | 2025-07 / 2026-04-13 | [59] | NV |
| 24 | BE → AEP | proveedor | Hasta 1 GW de SOFC | 2024-11 | prensa | NV |
| 25 | Brookfield → BE | financiamiento | Hasta 5 mil M USD | 2025-10 | prensa | NV |
| 26 | AMD → OpenAI | proveedor/inversión | 6 GW de Instinct; warrant de hasta 160 M acciones | 2025-10-06 | [61] | E |
| 27 | AVGO → OpenAI | proveedor | 10 GW de aceleradores propios, 2S26-2029 | 2025-10-13 | [62] | E |
| 28 | NVDA → OpenAI | proveedor/inversión | Carta de intención ≥10 GW; hasta 100 mil M USD | 2025-09-22 | [63] | E (LOI) |
| 29 | ORCL → OpenAI | nube | 4.5 GW Stargate; ~300 mil M USD (WSJ) | 2025-07-22 / 09-10 | [64] | NV |
| 30 | MSFT → OpenAI | nube/inversión | Compromiso de 250 mil M USD en Azure | 2025-10-28 | prensa | NV |
| 31 | AMZN → OpenAI | nube | 38 mil M USD a 7 años | 2025-11-03 | [65] | NV |
| 32 | CRWV → OpenAI | nube | Orden adicional de hasta ~6.5 mil M USD | 2025-09-25 | [66] | E |
| 33 | CRWV → META | nube | Hasta ~14.2 mil M USD a 2031 | 2025-09-30 | [67] | E |
| 34 | CRWV → META | nube | ~21 mil M USD más a 2032 | 2026-04-09 | [68] | E |
| 35 | CRWV → MSFT | cliente | MSFT ~62 % de ingresos de CRWV en 2024 | 2025 | memoria | NV |
| 36 | NBIS → MSFT | nube | 17.4 mil M USD (hasta 19.4) a 5 años | 2025-09-08 | [70] | E |
| 37 | IREN → MSFT | nube | 9.7 mil M USD a 5 años, GB300 | 2025-11-03 | [71] | E |
| 38 | DELL → IREN | proveedor | ~5.8 mil M USD de GPU y equipo | 2025-11-03 | [71] | E |
| 39 | WULF → Fluidstack (backstop GOOGL) | arrendamiento/financiamiento | >200 MW a 10 años; warrants ~8 % para Google | 2025-08-14 | [72] † | E |
| 40 | GOOGL → WULF | financiamiento | Backstop adicional 1.4 mil M; ~14 % pro forma | 2025-08-18 | EDGAR | E |
| 41 | CIFR → Fluidstack (backstop GOOGL) | arrendamiento/financiamiento | 168 MW a 10 años; warrants 24.2 M acciones | 2025-09-25 | [73b] † | E |
| 42 | NVDA → INTC | inversión | 5 mil M USD a 23.28 USD/acción; co-desarrollo x86 | 2025-09-18 / cierre 12-29 | [69] | E |
| 43 | GOOGL → Anthropic | nube | Hasta 1 M de TPU, >1 GW en 2026 | 2025-10-23 | [74b] | E |
| 44 | AMZN → Anthropic | inversión/nube | 4 mil M más (8 mil M total) | 2024-11-22 | prensa | NV |
| 45 | MSFT, NVDA → Anthropic | inversión/nube | MSFT hasta 5 y NVDA hasta 10 mil M; Anthropic compra 30 mil M de Azure | 2025-11-18 | prensa | NV |
| 46 | NVDA → clientes directos A y B | cliente | 22 % y 14 % de ingresos FY26 (sin nombre) | 10-K FY26 | [76] † | E |
| 47 | Proveedor X → SMCI | proveedor | 64.4 % de compras (casi seguro NVDA, sin nombre) | 10-K FY25 | [77] † | E (nombre NV) |
| 48 | CRDO → 2 clientes | cliente | 2 clientes >10 %; top-10 ~90 % | 10-K FY26 | [78] † | E (nombres NV) |
| 49 | CLS → 3 clientes | cliente | 32 / 14 / 12 % | 10-K FY25 | [79] | E parcial |

---

## D. Series de demanda "aguas arriba" (energía, construcción, comercio, materias primas)

Complementan las de `10` §B (TSMC, Taiwán, Corea, SIA, capex XBRL). Mismo esquema `chain_series_def/obs` con vintages.
**FRED estuvo en mantenimiento todo el día:** sus IDs quedan [NV] hasta confirmarlos.

| # | Serie | Fuente | Frec. | Publicación (point-in-time) | Histórico | Llave | Capa | Etiq. |
|---|---|---|---|---|---|---|---|---|
| D1 | Demanda horaria por balancing authority (EIA-930): demanda, pronóstico, generación por fuente | EIA API v2 `electricity/rto/region-data` | Horaria | ~1 h después de la hora | Archivos 2015+; **API desde 2019** | Gratis (registro) | L9 | E [80][81] |
| D2 | Ventas de electricidad por estado y sector (comercial VA, TX…) | EIA API `electricity/retail-sales` | Mensual | Con el Electric Power Monthly (~2 meses de rezago; próximo 23-oct-2026) | ~2001 [NV] | Gratis | L9 | E [81][82] |
| D3 | STEO (pronóstico oficial de demanda y precios) | EIA | Mensual | 1er-2º martes (próximo 10-nov-2026) | 1997+ [NV] | Gratis (API) | L9 | E [83] |
| D4 | EIA-860M: generadores existentes y **planeados** | EIA | Mensual | ~4 semanas (próximo 23-oct-2026) | 2015+ | No | L9/L10 | E [84] |
| D5 | Precio del uranio pagado por reactores (UMAR) | EIA | Anual | Julio (datos 2025: 58.46 USD/lb) | 1992+ | No | L9 uranio | E [85] |
| D6 | Henry Hub | EIA API `natural-gas/pri` | Diaria | Días | 1997+ | Gratis | L9 gas | E (ruta) |
| D7 | **Subasta de capacidad PJM (BRA)** | PJM (PDF/XLS) | Anual | **Evento con fecha**: 25/26 269.92; 26/27 329.17 (22-jul-2025, tope); 27/28 333.44 (17-dic-2025, tope); 28/29 325 (14-jul-2026, tope; faltaron 6,831 MW); **29/30 ~15-dic-2026** | 2007+ | No | L9/L10 | E parcial [86-88] |
| D8 | PJM Long-Term Load Forecast | PJM | Anual (enero) | Edición 2026: 14-ene-2026; ya "descuenta" solicitudes de data centers | Varias | No | L9 | E parcial [89] |
| D9 | PJM Data Miner 2 (carga, LMP) | PJM | Horaria | Casi tiempo real | Años | Gratis con cuenta; **prohíbe redistribuir** | L9 | E parcial [90] |
| D10 | **Cola de grandes cargas de ERCOT** | ERCOT (presentaciones al Board, PDF) | ~Mensual | ~410 GW (abr-2026) → ~474 GW (jun-2026), ~90 % data centers | 2022+ | No; **sin CSV**, se captura a mano | L9 | E parcial [91] |
| D11 | ERCOT Public API (carga, precios) | ERCOT | 5 min-horaria | Casi tiempo real | Desde 11-dic-2023 | Gratis; posible bloqueo fuera de EE.UU. [NV] | L9 | E parcial [92] |
| D12 | **Census C30 "Data center"** (gasto de construcción privada) | Census | Mensual | 1er día hábil, 10:00 ET, rezago 2 meses (2-nov-2026 = sep) | **Ene-2014+** | No (API sí) | L10/L11/L13 | E [93] |
| D13 | **Importaciones por HS**: 847150 (servidores), 847330 (partes), 854231 (procesadores/GPU), 851762 (equipo de red); 8418/8415 (enfriamiento) | Census International Trade API | Mensual | Con el FT-900, 8:30 ET, ~35 días (4-nov-2026 = sep) | 2010+ | Gratis | L2/L7/L8/L11 | E [94]; 8418/8415 NV |
| D14 | Cobre (IMF) | FRED `PCOPPUSDM` | Mensual | ~1-2 semanas | 1990+ | API gratis | L6/L10 | NV |
| D15 | Uranio (IMF) | FRED `PURANUSDM` | Mensual | Igual | 1990+ | Igual | L9 | NV |
| D16 | Producción y utilización de semis | FRED `IPG3344S`, `CAPUTLG3344S` | Mensual | ~día 15 | 1972+ | Igual | L2-L4 | NV |
| D17 | PPI de transformadores / equipo eléctrico | FRED/BLS `PCU335311335311`, `WPU117` | Mensual | ~día 15 | Varía | Igual | L10 | NV |
| D18 | Empleo en construcción no residencial | BLS `CES2023620001` | Mensual | 1er viernes | 1990s+ | No | L10 | E [95] |
| D19 | Contratos federales | USAspending API | Diaria | Días-semanas | FY2001+ [NV] | **No** | L1/L14 | E [97] |
| D20 | LBNL "Queued Up" (colas de interconexión) | LBNL | Anual | Edición 2025 el 15-dic-2025 | 2014+ | No | L9/L10 | E parcial [98] |
| D21 | LBNL Data Center Energy Report | LBNL/DOE | Puntual (19-dic-2024) | 176 TWh en 2023 (4.4 %) → 325-580 TWh en 2028 | — | No | Contexto | E parcial [99] |

**Las más útiles por capa:** L9 energía → D1 (diaria, temprana) y D7 (evento anual con fecha y gran sorpresa
potencial); L10 red → D7, D10, D4 y D17; construcción/enfriamiento/REITs → D12 (la más limpia); servidores y redes →
D13. Propuesta de **4 series nuevas** que caben en el tope de ≤ 12 de `10` §D.2 (habría que subir el tope a 16 o
quitar SIA): `EIA930_DEMAND_PJM_ERCOT_D` (agregado diario), `PJM_BRA_PRICE`, `CENSUS_C30_DATACENTER_M`,
`CENSUS_IMP_HS847150_M`.

---

## E. Universo propuesto

Archivo: [`docs/universo-ia-v0.csv`](../universo-ia-v0.csv) — columnas
`capa,ticker,nombre,tamano,liquidez_aprox_usd_dia,sic_mx,prioridad,nota`. **184 renglones: 150 acciones + 34 ETFs.**

| Capa | # | P0 (núcleo del grafo y benchmarks) | P1 (seguidores donde hay oportunidad) |
|---|---|---|---|
| L01 nube | 13 | MSFT AMZN GOOGL META ORCL | CRWV NBIS IREN APLD CIFR WULF |
| L02 diseño | 12 | NVDA AMD AVGO MRVL | ARM MPWR RMBS SITM NVTS |
| L03 memoria | 6 | MU SKHY | SNDK WDC STX |
| L04 foundry/OSAT | 7 | TSM | INTC ASX AMKR TSEM |
| L05 equipo | 13 | ASML AMAT LRCX KLAC | TER ONTO CAMT FORM AEIS |
| L06 materiales | 7 | — | ENTG AXTI FCX |
| L07 redes/ópticos | 11 | ANET COHR LITE | CRDO ALAB CIEN GLW FN APH AAOI |
| L08 servidores | 9 | SMCI DELL | HPE CLS FLEX |
| L09 energía | 23 | CEG VST TLN GEV CCJ | NRG NEE BE OKLO SMR LEU BWXT D AEP |
| L10 red eléctrica | 16 | ETN PWR | FIX EME MTZ CAT PRIM DY POWL IESC NVT |
| L11 enfriamiento | 7 | VRT | TT JCI MOD AAON |
| L12 agua | 6 | — | XYL ECL |
| L13 REITs | 4 | EQIX DLR | IRM |
| L14 software / perdedores | 16 | — | PLTR, ADBE |
| ETFs | 34 | SPY QQQ SMH SOXX IGV XLU GRID | XSD XLK AIQ ARTY AIPO URA NLR DTCR PHO EWT EWY |

**Criterios de prioridad:**
- **P0 (38):** los nodos que originan eventos (hiperescaladores, NVDA, TSM, ASML, MU) o que son el cuello de botella de
  su capa, más los ETFs benchmark. Son muy cubiertos: sirven como **fuente de la señal**, no como lugar donde
  esperar ventaja.
- **P1 (74):** mid/small con arista documentada hacia un P0, liquidez ≥ 10 M USD/día y cobertura media-baja. Aquí
  se prueban H-IA3 (líder → seguidores) y H-IA6 (relojes distintos).
- **P2 (72):** contexto, capas lentas (agua, utilities reguladas), perdedores y ETFs redundantes.
- **Regla de crecimiento** (igual que `10` §D.2): un ticker pasa de P2 a P1 solo si una hipótesis pre-registrada lo
  usa. El grafo operativo arranca con **P0 + P1 = 112 nodos**: eso rompe el tope de 40 nodos de `10`. Propuesta: el
  tope de 40 aplica a **aristas curadas a mano**; los nodos se pueden tener todos porque las aristas `etf_member` y
  `competidor` (misma capa) salen automáticas.

**Para capital chico y SIC:** de los 112 P0+P1, los que **no** están en el SIC (TLN, IREN, APLD, CAMT, FORM, AEIS,
AXTI, AAOI, SMR, LEU, POWL, IESC, NVT, MOD, AIPO) solo se pueden operar por Alpaca. Si Kike quiere todo en el SIC,
esos se quedan como **nodos de señal** (se observan, no se operan).

**Antes de usar el CSV:** (1) recalcular liquidez y tamaño con barras de Alpaca; (2) verificar la serie de SK hynix
en el SIC (la razón social "SK HYNIX INC." puede ser la acción coreana y no el ADR); (3) confirmar en la ficha de la
BMV que cada clave esté **activa** (la lectura del Excel no incluyó la columna de estatus).

---

## F. Incertidumbres abiertas

1. **Tamaño y liquidez del CSV son aproximados de memoria [NV].** Con la rotación de 2025-2026 algunos rangos pueden
   estar muy mal (sobre todo exmineras, nucleares chicas y memoria). Se recalculan con Alpaca antes de cualquier
   prueba.
2. **SIC:** verificado por razón social en el Excel de la BMV; BIVA no se pudo leer (JavaScript). Una emisora "No" en
   BMV podría estar en BIVA. Falta confirmar el estatus activo de cada clave y la serie de SKHY.
3. **FRED caído:** los IDs D14-D17 quedan [NV].
4. **Aristas de prensa [NV]:** Oracle-OpenAI 300 mil M, Microsoft-OpenAI 250 mil M, Bloom-Oracle/AEP, Brookfield con
   Microsoft/Google, Kairos-Google y CRWV-MSFT 62 % hay que confirmarlas con el 8-K/10-K o el comunicado original.
   Nvidia-OpenAI es carta de intención, no contrato.
5. **Capacidad de ASML (EUV/High-NA por año):** no la verifiqué; leer el 20-F 2025 y el último 6-K.
6. **Ejemplo DeepSeek (27-ene-2025):** las caídas de energía y eléctricas que cito son de memoria; hay que medirlas con
   barras para que sirva como prueba del modelo de propagación.
7. **Páginas de ETFs que no cargaron** (VanEck, Invesco, Sprott, Pacer, WisdomTree): sus cifras son de terceros.
   Datos contradictorios: AUM de SRVR; volumen de XSD.
8. **Datos de 2026 extraordinarios** (backlog de GEV de 116 GW, cola ERCOT de 474 GW, subastas PJM en el tope, contratos
   de decenas de miles de millones): vienen de documentos oficiales o PDFs vía buscador, pero conviene que Kike los
   revise a ojo.
9. **Página de DTCR (Global X) traía texto escondido con instrucciones dirigidas a IA:** se ignoró y solo se tomaron los
   datos del fondo. Es un recordatorio de que el texto que ingiera el pipeline puede traer inyecciones: los
   clasificadores LLM deben tratar todo documento externo como dato, nunca como instrucción.
10. **Tope del grafo:** P0+P1 = 112 nodos vs. el tope de 40 de `10`. Hay que decidir si el tope es de nodos o de
    aristas curadas (propuesta en §E).

---

## G. Fuentes numeradas (todas consultadas el 2026-10-21)

### SIC México
1. BMV — Información de emisoras, descarga Excel "Mercado Global" (POST). https://www.bmv.com.mx/es/Grupo_BMV/Informacion_de_emisora/_rid/541/_mto/3/_mod/doDownload?idTipoMercado=CGEN_GLOB ; página: https://www.bmv.com.mx/es/emisoras/informacion-de-emisoras [E]
2. BMV — ficha NVDA (SIC, activa desde 18-feb-2011). https://www.bmv.com.mx/es/emisoras/perfil/NVDA-7496 [E]
3. BMV — Mercado Global. https://www.bmv.com.mx/es/mercados/mercado-global [E]
4. GBM — comisiones (solo Trading MX; el costo del SIC no aparece). https://gbm.com/faqs/que-comisiones-cobran-al-invertir-en-gbm/ [E]; El CEO — listados del SIC 2025. https://elceo.com/mercados/mas-acciones-de-wall-street-en-la-bmv-crecen-listados-de-acciones-y-etfs/ [NV]

### ETFs
5. iShares SOXX. https://www.ishares.com/us/products/239705 [E]
6. SMH (tercero). https://stockanalysis.com/etf/smh/ [NV]
7. SPDR XSD. https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-semiconductor-etf-xsd [E]
8. PSI (tercero). https://stockanalysis.com/etf/psi/ [NV]
9. SOXQ (tercero). https://stockanalysis.com/etf/soxq/ [NV]
10. Global X URA. https://www.globalxetfs.com/funds/ura/ [E]
11. URNM (tercero). https://stockanalysis.com/etf/urnm/ [NV]
12. NLR (tercero). https://stockanalysis.com/etf/nlr/ [NV]
13. NUKZ (tercero). https://stockanalysis.com/etf/nukz/ [NV]
14. SPDR XLU. https://www.ssga.com/us/en/intermediary/etfs/ (ficha XLU) [E]
15. Vanguard VPU, ficha jun-2026. https://fund-docs.vanguard.com/F0960.pdf [E]
16. First Trust GRID. https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=GRID [E]
17. Global X PAVE. https://www.globalxetfs.com/funds/pave/ [E]
18. Global X AIQ. https://www.globalxetfs.com/funds/aiq/ [E]
19. Global X BOTZ. https://www.globalxetfs.com/funds/botz/ [E]
20. ROBO Global. https://www.roboglobaletfs.com/robo [E]
21. Roundhill CHAT. https://www.roundhillinvestments.com/etf/chat/ [E]
22. Invesco IGPT. https://www.invesco.com/us/financial-products/etfs/product-detail?audienceType=Investor&ticker=IGPT [E]
23. iShares ARTY. https://www.ishares.com/us/products/297905 [E]
24. SRVR (tercero). https://stockanalysis.com/etf/srvr/ [NV]
25. Global X DTCR. https://www.globalxetfs.com/funds/dtcr/ [E]
26. PHO (tercero). https://stockanalysis.com/etf/pho/ [NV]
27. CGW (tercero). https://stockanalysis.com/etf/cgw/ [NV]
28. First Trust FIW. https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=FIW [E holdings / NV gasto]
29. iShares ICLN. https://www.ishares.com/us/products/239738 [E]
30. TAN (tercero). https://stockanalysis.com/etf/tan/ [NV]
31. Global X LIT. https://www.globalxetfs.com/funds/lit/ [E]
32. Global X COPX. https://www.globalxetfs.com/funds/copx/ [E]
33. SPDR XLK. https://www.ssga.com/us/en/intermediary/etfs/ (ficha XLK) [E]
34. iShares IGV. https://www.ishares.com/us/products/239771 [E / holdings NV]
35. WCLD (tercero). https://stockanalysis.com/etf/wcld/ [NV]
36. iShares POWR (ex-FILL). https://www.ishares.com/us/products/239653 [E / holdings NV]
37. Global X ZAP. https://www.globalxetfs.com/funds/zap/ [E]
38. Defiance AIPO. https://www.defianceetfs.com/aipo/ [E]
39. ALPS ELFY. https://www.alpsfunds.com/exchange-traded-funds/elfy [E]
40. VanEck RACK (la página no cargó; buscador y prospecto). https://www.vaneck.com/us/en/investments/data-center-supply-chain-etf-rack/ [NV]
41. First Trust RCTR. https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=RCTR [E]
42. Themes URAN. https://www.themesetfs.com/etfs/uran [E / AUM NV]

### Aristas (contratos y filings)
43. Constellation 8-K (Crane/Microsoft), 2024-09-20. https://www.sec.gov/Archives/edgar/data/1868275/000186827524000058/ceg-20240920.htm [E]
44. WNN — Talen vende campus a Amazon, 2024-03. https://world-nuclear-news.org/articles/talen-sells-carbon-free-data-centre-to-amazon-clou [NV]
45. Talen 8-K (PPA Amazon 1.92 GW), 2025-06-11. https://www.sec.gov/Archives/edgar/data/1622536/000162828025030559/ [E]
46. Constellation — Meta/Clinton, 2025-06-03. https://www.constellationenergy.com/newsroom/2025/constellation-meta-sign-20-year-deal-for-clean-reliable-nuclear-energy-in-illinois.html [E]
47. Vistra 8-K (Comanche Peak), 2025-09-29. https://www.sec.gov/Archives/edgar/data/1692819/000119312525221774/d43667d8k.htm ; 10-K FY25: https://www.sec.gov/Archives/edgar/data/1692819/000169281926000006/vistra-20251231.htm [E]
48. Vistra 8-K (Meta 2,609 MW), 2026-01-09. https://www.sec.gov/Archives/edgar/data/1692819/000119312526008508/d20785d8k.htm [E]
49. Oklo-Meta (reimpresión de Business Wire), 2026-01-09. https://www.joplinglobe.com/region/national_business/oklo-meta-announce-agreement-in-support-of-1-2-gw-nuclear-energy-development-in-southern/article_292a6204-d9b2-5880-a7bf-bfa8739c6e88.html [NV]
50. ANS — Meta con Vistra, Oklo y TerraPower, 2026-01-12. https://www.ans.org/news/2026-01-12/article-7666/meta-strikes-deals-with-vistra-oklo-terrapower/ [NV]
51. WNN — Google, Kairos y TVA, 2025-08. https://world-nuclear-news.org/articles/google-kairos-power-tva-announce-collaboration [NV]
52. NextEra 8-K 3T25 (EX-99, Duane Arnold-Google), adsh 0000753308-25-000055. https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000753308&type=8-K [E]
53. Google — Elementl, 2025-05-07. https://blog.google/feed/google-and-elementl-nuclear-energy-site-development/ [E]
54. S&P Global — Amazon, X-energy, Energy Northwest y Dominion, 2024-10-16. https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/101624-amazon-signs-deals-to-help-spur-new-small-nuclear-reactors-in-virginia-washington [NV]
55. Cleary — Alphabet compra Intersect Power, 2025-12. https://www.clearygottlieb.com/news-and-insights/news-listing/alphabet-in-4-75-billion-acquisition-of-intersect-power [NV]
56. Constellation cierra Calpine, 2026-01-07 (comunicado reproducido). https://www.streetinsider.com/Press+Releases/Constellation+Completes+Calpine+Transaction%2C+Powering+America%E2%80%99s+Clean+Energy+Future/25820367.html [E, 8-K por leer]
57. DCD — NRG compra activos de LS Power. https://www.datacenterdynamics.com/en/news/nrg-energy-strikes-12bn-deal-with-ls-power-for-18gw-of-power-generation-assets/ [NV]
58. Utility Dive — NRG, data centers en Texas. https://www.utilitydive.com/news/nrg-energy-data-center-texas-earnings/813076/ [NV]
59. DCD — Oracle amplía Bloom a 2.8 GW, 2026-04. https://www.datacenterdynamics.com/en/news/oracle-expands-fuel-cell-supply-deal-with-bloom-energy-to-28gw/ [NV]
60. GE Vernova 8-K 2T26, 2026-07-22. https://www.sec.gov/Archives/edgar/data/0001996810/000199681026000147/gevpressrelease2q26.htm [E]
61. AMD 8-K (OpenAI), 2025-10-06. https://www.sec.gov/Archives/edgar/data/2488/000119312525230895/d28189d8k.htm [E]
62. OpenAI — Broadcom, 2025-10-13. https://openai.com/index/openai-and-broadcom-announce-strategic-collaboration/ [E]
63. NVIDIA — OpenAI 10 GW, 2025-09-22. https://investor.nvidia.com/news/press-release-details/2025/OpenAI-and-NVIDIA-Announce-Strategic-Partnership-to-Deploy-10-Gigawatts-of-NVIDIA-Systems/ [E]
64. DCD — Oracle-OpenAI 300 mil M (reporte WSJ). https://www.datacenterdynamics.com/en/news/openai-signs-300bn-cloud-deal-with-oracle-report/ [NV]
65. SD Times — AWS-OpenAI 38 mil M. https://sdtimes.com/ai/openai-and-aws-announce-38-billion-deal-for-compute-infrastructure/ [NV]
66. CoreWeave 8-K (OpenAI), 2025-09-25. https://www.sec.gov/Archives/edgar/data/1769628/000176962825000050/crwv-20250925.htm [E]
67. CoreWeave 8-K (Meta 14.2 mil M), 2025-09-30. https://www.sec.gov/Archives/edgar/data/1769628/000119312525216497/d17274d8k.htm [E]
68. CoreWeave 8-K (Meta 21 mil M), 2026-04-09. https://www.sec.gov/Archives/edgar/data/1769628/000176962826000154/crwv-20260331.htm [E]
69. Intel 8-K (inversión de NVIDIA), adsh 0000050863-25-000155 y 0000050863-25-000204. https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000050863&type=8-K [E]
70. Nebius 6-K (Microsoft), 2025-09-08. https://www.sec.gov/Archives/edgar/data/1513845/000110465925088312/tm2525580d1_6k.htm [E]
71. IREN — contrato con Microsoft y compra a Dell, 2025-11-03. https://iren.gcs-web.com/news-releases/news-release-details/iren-secures-97bn-ai-cloud-contract-microsoft [E]
72. TeraWulf 8-K (Fluidstack/Google), 2025-08-14. https://www.sec.gov/Archives/edgar/data/1083301/000110465925078084/tm2523008d2_8k.htm [E]
73b. Cipher 8-K (Fluidstack/Google), 2025-09-25. https://www.sec.gov/Archives/edgar/data/1819989/000095010325012168/dp234624_8k.htm [E]
74b. Anthropic — TPU de Google, 2025-10-23. https://www.anthropic.com/news/expanding-our-use-of-google-cloud-tpus-and-services [E]
76. NVIDIA 10-K FY2026. https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm [E]
77. Super Micro 10-K FY2025. https://www.sec.gov/Archives/edgar/data/1375365/000137536525000027/smci-20250630.htm [E]
78. Credo 10-K FY2026. https://www.sec.gov/Archives/edgar/data/0001807794/000162828026043303/crdo-20260502.htm [E]
79. Celestica 10-K FY2025. https://www.sec.gov/Archives/edgar/data/1030894/000103089426000011/cls-20251231.htm [E parcial]
80b. Astera Labs 10-K FY2025 (concentración citada por terceros). https://www.sec.gov/Archives/edgar/data/1736297/000173629726000010/alab-20251231.htm [NV]

### Series
80. EIA-930 — About. https://www.eia.gov/electricity/930-content/about.html [E]
81. EIA Open Data (API v2). https://www.eia.gov/opendata/ [E]
82. EIA Electric Power Monthly. https://www.eia.gov/electricity/monthly/ [E]
83. EIA STEO. https://www.eia.gov/outlooks/steo/ [E]
84. EIA-860M. https://www.eia.gov/electricity/data/eia860m/ [E]
85. EIA Uranium Marketing Annual Report. https://www.eia.gov/uranium/marketing/ [E]
86. PJM BRA 2026/27. https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2026-2027/2026-2027-bra-report.pdf [E parcial]
87. PJM BRA 2027/28. https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2027-2028/2027-2028-bra-report.pdf [E parcial]
88. PJM BRA 2028/29. https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2028-2029/2028-2029-bra-results-report.pdf [E parcial]
89. PJM Load Report 2026. https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf [E parcial]
90. PJM Data Miner 2 API guide. https://pjm.com/-/media/etools/data-miner-2/data-miner-2-api-guide.ashx [E parcial]
91. ERCOT — panel del Senado, jul-2026. https://www.ercot.com/files/docs/2026/07/29/ERCOT-Senate-July-29-Panel-1-Assessing-The-Grid.pdf [E parcial]
92. ERCOT Public API — registro y autenticación. https://developer.ercot.com/applications/pubapi/user-guide/registration-and-authentication ; https://apiexplorer.ercot.com/support [E parcial]
93. Census C30 — definiciones y calendario. https://www.census.gov/construction/c30/definitions.html ; https://www.census.gov/construction/c30/release.html [E]
94. Census International Trade API y calendario FT-900. https://www.census.gov/data/developers/data-sets/international-trade.html ; https://www.census.gov/foreign-trade/schedule.html [E]
95. BLS CES2023620001. https://data.bls.gov/timeseries/CES2023620001 [E]
96. SEC — EDGAR full-text search FAQ. https://www.sec.gov/edgar/search/efts-faq.html [E]
97. USAspending API. https://api.usaspending.gov/docs/endpoints [E]
98. LBNL Queued Up 2025. https://emp.lbl.gov/publications/queued-2025-edition-characteristics [E parcial]
99. LBNL 2024 Data Center Energy Usage Report. https://energyanalysis.lbl.gov/publications/2024-lbnl-data-center-energy-usage-report [E parcial]
