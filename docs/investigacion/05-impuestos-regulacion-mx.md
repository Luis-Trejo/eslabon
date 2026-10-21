# 05 · Impuestos y regulación en México para operar acciones/ETFs extranjeros

> **AVISO IMPORTANTE: documento INFORMATIVO, no es asesoría fiscal ni legal.** Lo armé leyendo el texto de las leyes y algunos criterios del SAT para entender el panorama y diseñar el sistema. **Antes de abrir cuenta, operar o declarar, revísalo con un contador público (de preferencia alguien con experiencia en inversiones en el extranjero).** Las leyes y la Resolución Miscelánea cambian cada año.
>
> Fecha de investigación: **2026-10-21**. Perfil: persona física residente fiscal en México, asalariada/profesionista, que opera acciones/ETFs de EE.UU., Corea y Hong Kong/China con broker extranjero (IBKR / Alpaca), montos chicos (5,000–20,000 MXN) y trading algorítmico frecuente (días a semanas).
>
> Etiquetas que uso:
> - **[EVIDENCIA]**: texto legal o documento oficial que leí directamente (cito fuente).
> - **[INTERPRETACIÓN]**: lectura mía o de despachos/blogs especializados; razonable, pero discutible.
> - **[NO VERIFICADO]**: dato que no pude confirmar en fuente oficial durante esta investigación.

---

## 1. Resumen ejecutivo

1. **La LISR no se reformó para 2026.** El texto vigente en diputados.gob.mx marca como última reforma la del DOF 01-04-2024 [1]. La "reforma fiscal 2026" tocó sobre todo la LIF (por ejemplo, la retención anual sobre intereses sube a 0.90% [9]), el CFF (última reforma DOF 09-04-2026 [2]) y otras leyes. La RMF 2026 se publicó el 28-12-2025 y tuvo su Primera Modificación el 09-07-2026 [7][8]. **[EVIDENCIA]**
2. **Ganancias por vender acciones** (LISR Título IV, Capítulo IV, Sección II, **art. 129**): se paga **10% definitivo** sobre la ganancia neta del año cuando la venta es en bolsa mexicana (BMV/BIVA) **o** cuando son **acciones de empresas extranjeras listadas en el SIC** [1]. El **criterio normativo del SAT 37/ISR/N** dice expresamente que esas acciones del SIC pagan 10% **"con independencia de que su enajenación no se realice a través de un intermediario del mercado de valores mexicano"** [4]. O sea: **una acción de EE.UU. listada en el SIC (AAPL, MSFT, etc.) vendida en IBKR también puede tributar al 10%.** **[EVIDENCIA]**
3. **Si la acción NO está en el SIC** (la mayoría de las acciones coreanas y de Hong Kong, y muchas small caps de EE.UU.), el art. 129 no aplica. La ganancia **se acumula** a tus demás ingresos y paga a **tasa progresiva** (hasta 35%), como "enajenación de bienes" (arts. 119-128). Encima, hay un tema feo con el **pago provisional del 20% sobre el monto total de la venta, en los 15 días siguientes** (art. 126) [1]. **[EVIDENCIA en el texto; cómo se aplica en la práctica: INTERPRETACIÓN, pregúntalo al contador]**
4. **ETFs** extranjeros vendidos con broker extranjero: la fracción II del art. 129 exige que la venta sea en bolsa mexicana, y el criterio 37/ISR/N solo habla de "acciones". **No es seguro que el 10% aplique a ETFs vendidos en IBKR**, aunque estén en el SIC. **[INTERPRETACIÓN / zona gris]**
5. **Las pérdidas** del régimen del 10% solo se compensan contra ganancias del mismo régimen, en el año o en los **10 siguientes**, actualizadas [1]. Las pérdidas del régimen acumulable **no se pueden restar del sueldo** (art. 122) [1]. **[EVIDENCIA]**
6. **Dividendos extranjeros** (art. 142 fr. V): **se acumulan** a la tasa progresiva **y además** se paga un **10% adicional definitivo a más tardar el día 17 del mes siguiente** [1]. La retención en el extranjero se acredita (art. 5), pero **solo hasta la tasa del tratado**. **EE.UU. retiene 10% con W-8BEN** (sin formulario, 30%) [5]. Hong Kong: 0% [11]. Corea: 22% por default y probablemente 15% con tratado [12] **[NO VERIFICADO la tasa de tratado]**.
7. **Hong Kong e Islas Caimán están en la lista de territorios** de la disposición transitoria (Art. Noveno, fr. XLII) **por los que se tiene que presentar la declaración informativa del Título VI (REFIPRE) en febrero** (art. 178, segundo párrafo) [1]. Muchas acciones de HK (Tencent, Alibaba, Meituan, Xiaomi...) son de empresas constituidas en Caimán. **Esto puede generar una obligación informativa extra aunque no haya REFIPRE.** Una cuenta en un broker de EE.UU., por sí sola, no es REFIPRE. **[EVIDENCIA la lista; aplicarla a acciones cotizadas: INTERPRETACIÓN]**
8. **Es legal** que una persona en México, **por iniciativa propia**, abra cuenta con un broker extranjero. La LMV restringe a **quien presta servicios de intermediación en México**, no al inversionista (art. 9: los valores extranjeros solo se pueden intermediar *en México* a través del SIC, y "la compra y venta de valores podrá realizarse por cualquier persona") [3]. **[EVIDENCIA + INTERPRETACIÓN]**
9. **FATCA/CRS**: IBKR LLC y Alpaca (EE.UU.) reportan al IRS, y por el acuerdo FATCA recíproco el SAT recibe por lo menos los dividendos e intereses de fuente EE.UU. Si la cuenta queda en una entidad de IBKR fuera de EE.UU. (Irlanda, HK, Canadá, etc.), se reporta por **CRS** con saldo incluido. **Asume que el SAT se va a enterar.** **[INTERPRETACIÓN con base legal en CFF 32-B Bis]**
10. **Sanciones de EE.UU.** (EO 14032, lista NS-CMIC de OFAC) prohíben a las *U.S. persons* comprar valores de ciertas empresas chinas. Kike no es *U.S. person*, pero **el broker de EE.UU. sí lo es y puede bloquear esas órdenes**. El sistema debe tener una lista negra [13].

**Conclusión de diseño:** el sistema tiene que clasificar cada instrumento por **régimen fiscal** (SIC/10% vs. acumulable vs. ETF dudoso) y registrar cada operación con fecha, TC del DOF, comisiones, y el costo promedio por emisora en MXN. Con montos chicos y mucha rotación, **operar instrumentos que no están en el SIC (Corea/HK) puede salir carísimo en impuestos y en trámites**.

---

## 2. ISR por ganancias en venta de acciones

### 2.1 Mapa de regímenes

| Caso | Régimen | Tasa | Quién calcula | Fuente |
|---|---|---|---|---|
| (a) Casa de bolsa mexicana, BMV/BIVA, incluyendo el SIC | Art. 129 fr. I-II | 10% definitivo sobre la ganancia neta anual | La casa de bolsa calcula y entrega constancia; tú pagas en la anual | [1] **[EVIDENCIA]** |
| (b1) Broker extranjero, **acción extranjera listada en el SIC** | Art. 129 fr. I + criterio 37/ISR/N | 10% definitivo | **Tú** calculas; guardas estados de cuenta | [1][4] **[EVIDENCIA]** |
| (b2) Broker extranjero, **acción mexicana** en un mercado reconocido de un país con tratado (p. ej. ADR de AMX en NYSE) | Art. 129 fr. III | 10% definitivo | Tú | [1] **[EVIDENCIA]** |
| (b3) Broker extranjero, **ETF** listado en el SIC (SPY, VOO, QQQ, EWY…) | ¿Art. 129 fr. II? Exige venta en bolsa mexicana | ¿10%? o acumulable | Tú | [1] **[INTERPRETACIÓN / zona gris]** |
| (b4) Broker extranjero, **acción NO listada en el SIC** (KRX, HKEX, small caps de EE.UU.) | Título IV Cap. IV (arts. 119-128), enajenación de bienes | Se acumula, tarifa del art. 152 (1.92%–35%) | Tú; posible pago provisional del art. 126 | [1] **[EVIDENCIA + INTERPRETACIÓN]** |

**¿Título VI? ¿Art. 161?** No aplican a este caso. El **art. 161** es para **residentes en el extranjero** que venden acciones mexicanas. El **Título VI** (REFIPRE, arts. 176-178) grava ingresos que obtienes **a través de entidades o figuras extranjeras** (sociedades, fideicomisos), no una cuenta de inversión a tu nombre [1]. Lo único del Título VI que sí podría tocarte es la **declaración informativa** por territorios de la lista (ver §4.3). **[EVIDENCIA + INTERPRETACIÓN]**

### 2.2 Texto clave del art. 129 LISR [1] **[EVIDENCIA]**

- **Fr. I:** acciones de sociedades mexicanas vendidas en bolsas concesionadas, "o de acciones emitidas por sociedades extranjeras **cotizadas en dichas bolsas** de valores". Nota la redacción: para las extranjeras basta con que estén *cotizadas* en bolsa mexicana (o sea, en el SIC).
- **Fr. III:** acciones de sociedades **mexicanas** vendidas en mercados reconocidos (CFF 16-C fr. II) de países con tratado para evitar la doble tributación.
- **La ganancia se calcula sumando las de todas las emisoras** y todos los intermediarios, "o entidades financieras extranjeras con los que tenga un contrato de intermediación". El artículo ya contempla brokers extranjeros.
- **Párrafo para brokers extranjeros:** quien opere con "entidades financieras extranjeras que no estén autorizados conforme a la Ley del Mercado de Valores, deberán calcular la ganancia o pérdida fiscales del ejercicio y, en su caso, el impuesto [...] así como tener a disposición de la autoridad fiscal los estados de cuenta" con la información de cada mes.
- **Declaración:** se presenta "de manera conjunta a la declaración anual a que se refiere el artículo 150". No hay pagos provisionales en este régimen.
- **Exclusiones** (numerales 1-4 del final): no aplica si tienes 10% o más de la emisora, a operaciones fuera de bolsa o cruces protegidos, etc. Con montos chicos no te afecta.

**Criterio normativo 37/ISR/N (SAT)** [4] **[EVIDENCIA]**: con base en el art. 129 fr. I y el art. 9 de la LMV, las ganancias por vender acciones de sociedades extranjeras listadas en el SIC de BMV o BIVA tributan al 10%, "con independencia de que su enajenación no se realice a través de un intermediario del mercado de valores mexicano". Su antecedente es el criterio 46/2014/ISR (oficio 600-04-07-2014-6961). Los criterios normativos obligan a la autoridad, no al contribuyente, pero dan mucha certeza. **Pendiente: confirmar que siga en el Anexo 7 de la RMF 2026.**

**Implicación práctica [INTERPRETACIÓN]:** antes de operar cualquier ticker de EE.UU., verifica **si está listado en el SIC** (BMV y BIVA publican sus listados). La lista cambia, así que **guarda evidencia de que estaba listado en la fecha de venta** (captura o descarga del listado).

### 2.3 Cálculo de la ganancia, régimen del 10% (art. 129 inciso a) [1] **[EVIDENCIA]**

```
Ganancia por emisora = (Precio de venta − comisiones de venta)
                       − Costo promedio de adquisición actualizado (incluye comisiones de compra)

Costo promedio de adquisición = monto efectivamente pagado por las compras / número de acciones compradas
Actualización: desde la fecha de adquisición hasta el mes inmediato anterior a la venta (factor INPC)
```

- **Costo PROMEDIO por emisora**, no FIFO ni lotes específicos. Con trading frecuente hay que llevar un **costo promedio móvil por emisora** (y por contrato de intermediación). **[INTERPRETACIÓN sobre cómo se "reinicia" el promedio al cerrar posición a cero: pregúntalo al contador.]**
- **Factor de actualización** = INPC del mes anterior a la venta / INPC del mes de la compra. Si sale menor que 1, se usa 1 (CFF art. 17-A). Con operaciones de días o semanas, el factor casi siempre va a ser 1 o muy cercano a 1. **[EVIDENCIA CFF; el detalle del 17-A no lo releí en esta sesión]**
- **Conversión a pesos (CFF art. 20)** [2] **[EVIDENCIA]**: "se considerará el tipo de cambio a que se haya adquirido la moneda extranjera de que se trate y no habiendo adquisición, se estará al tipo de cambio que el Banco de México publique en el Diario Oficial de la Federación el día anterior a aquél en que se causen las contribuciones". Para monedas distintas al USD (KRW, HKD) se multiplica el TC del dólar por la equivalencia de la **tabla mensual de Banxico** publicada en el DOF en la primera semana del mes siguiente.
  - **[INTERPRETACIÓN]** Lo más común es valuar cada compra y cada venta al **TC FIX publicado en el DOF el día anterior** a la operación. Ojo: el TC que sale en el DOF el día D es el FIX que Banxico determinó el día hábil anterior. También existe la opción de usar el "TC al que adquiriste la divisa", pero es difícil de rastrear si tienes USD en la cuenta del broker.
- **Ganancia cambiaria dentro de la acción:** como costo y venta se convierten a pesos en sus fechas respectivas, el efecto del tipo de cambio queda dentro de la ganancia o pérdida de la acción. **[INTERPRETACIÓN]**

### 2.4 Cálculo, régimen acumulable (acciones no SIC) [1] **[EVIDENCIA]**

- Ingreso = contraprestación (art. 119). Deducciones (art. 121): costo comprobado de adquisición actualizado (para acciones, el **costo promedio por acción del art. 22**, pensado para acciones de sociedades mexicanas, con ajustes por CUFIN, lo que lo hace incómodo para acciones extranjeras **[INTERPRETACIÓN]**) y las comisiones.
- **Art. 120:** la ganancia se divide entre los años de tenencia (máximo 20), esa parte se acumula y el resto paga a la tasa efectiva. Con tenencias de días, en la práctica **se acumula todo** a tu tasa marginal. **[INTERPRETACIÓN]**
- **Pago provisional (art. 126):** "Tratándose de la enajenación de otros bienes, el pago provisional será por el monto que resulte de aplicar la tasa del 20% sobre el monto total de la operación [...] En el caso de que el adquirente no sea residente en el país [...] el enajenante enterará el impuesto correspondiente mediante declaración [...] dentro de los quince días siguientes a la obtención del ingreso." Hay una excepción para pagar un provisional menor si se cumplen requisitos del Reglamento.
  - **[INTERPRETACIÓN, riesgo alto]** Leído al pie de la letra, cada venta de una acción coreana o de HK podría generar un pago provisional del 20% **sobre el monto vendido**, no sobre la ganancia. Para trading algorítmico frecuente esto es inviable. En la práctica muchos contribuyentes no lo hacen y solo declaran en la anual, pero es un riesgo. **Pregunta obligada para el contador.**
- **Pérdidas (arts. 121-122):** se dividen entre los años de tenencia y **no se pueden restar de sueldos y salarios** (Capítulos I y II); solo de otros ingresos acumulables del año y de los **3 siguientes**. Además, para acciones hay requisitos del Reglamento.

### 2.5 Pérdidas: resumen

| Régimen | ¿Contra qué se compensa? | Plazo | Fuente |
|---|---|---|---|
| 10% (art. 129) | Solo contra ganancias del mismo régimen del 129 | Año + 10 siguientes, actualizadas; si pudiste usarla y no la usaste, la pierdes | [1] **[EVIDENCIA]** |
| Acumulable (arts. 121-122) | Contra otros ingresos acumulables, **excepto sueldos y honorarios** | Año + 3 siguientes | [1] **[EVIDENCIA]** |
| Cruzadas (pérdida en SIC contra ganancia en KRX, o al revés) | Probablemente **no** se puede | — | **[INTERPRETACIÓN]** |

México **no tiene una regla tipo "wash sale"** como la de EE.UU. **[INTERPRETACIÓN / NO VERIFICADO]**

### 2.6 ¿Qué cobra el país de origen sobre las ganancias?

- **EE.UU.:** en general no grava las ganancias de capital de un no residente que no está físicamente en EE.UU. 183 días o más (IRC 871(a)(2)). Con W-8BEN, el broker no retiene nada sobre las ventas. **[INTERPRETACIÓN; no consulté el IRC directamente]**
- **Corea:** en general no grava a no residentes con participaciones chicas en acciones listadas (el umbral típico es 25% o más). **[NO VERIFICADO]**
- **Hong Kong:** no grava ganancias de capital. **[INTERPRETACIÓN, conocido; no verificado en esta sesión]**

---

## 3. Dividendos extranjeros

### 3.1 Tratamiento en México (art. 142 fr. V y art. 145 LISR) [1] **[EVIDENCIA]**

- Los dividendos de sociedades residentes en el extranjero **se acumulan** a tus demás ingresos.
- **Además**, se entera un **10% adicional definitivo** sobre el dividendo "efectivamente distribuido por el residente en el extranjero, sin incluir el monto del impuesto retenido", **a más tardar el día 17 del mes siguiente** a cuando lo cobraste. **[INTERPRETACIÓN]** No es claro si la base es el bruto o el neto de la retención extranjera; pregúntalo al contador.
- **Art. 145:** si los ingresos del Capítulo IX son periódicos, hay **pagos provisionales mensuales** con la tarifa del art. 96 sobre el ingreso del mes, sin deducciones. Si son esporádicos, un 20% en 15 días. **[EVIDENCIA el texto; si aplica a dividendos de cartera: INTERPRETACIÓN]**
- Vía casa de bolsa mexicana (SIC), el intermediario normalmente retiene el 10% adicional, pero **el dividendo de una empresa extranjera se sigue acumulando**. O sea, el SIC **no** te da tratamiento preferente en dividendos como sí lo hace en ganancias. **[INTERPRETACIÓN / NO VERIFICADO el detalle de la retención en la RMF 2026]**

### 3.2 Acreditamiento de impuesto extranjero (art. 5 LISR) [1] **[EVIDENCIA]**

- Puedes acreditar el ISR pagado en el extranjero por ingresos de fuente extranjera, **siempre que el ingreso que acumules incluya ese impuesto** (o sea, acumulas el **bruto**).
- **Límite para personas físicas:** el impuesto mexicano que corresponda a los ingresos de fuente extranjera, **calculado por país**.
- **Clave:** "Los contribuyentes que hayan pagado en el extranjero el impuesto sobre la renta en un monto que **exceda al previsto en el tratado** [...] sólo podrán acreditar el excedente [...] una vez agotado el procedimiento de resolución de controversias". **Si no entregas el W-8BEN y te retienen 30%, en la práctica solo acreditas 10%.**
- Lo no acreditable dentro de los límites se puede llevar a los **10 ejercicios siguientes**. El excedente no es deducible.
- Para retenciones de países con acuerdo amplio de intercambio de información, basta con una **constancia de retención** (el 1042-S o el estado de cuenta anual del broker).

### 3.3 Tasas de retención en origen

| País | Retención sin tratado | Con tratado para residente MX (cartera) | Requisito | Estado |
|---|---|---|---|---|
| EE.UU. | 30% | **10%** (art. 10(2) del tratado y 2.º protocolo; 5% solo para sociedades con 10% o más) | **W-8BEN** en el broker (vigencia aprox. 3 años calendario) | **[EVIDENCIA]** IRS Table 1, Rev. May 2023 [5][6] |
| Corea del Sur | **22%** (incluye impuesto local) | Probablemente **15%** | Constancia de residencia fiscal; muchos brokers retienen 22% por default | 22%: [12] **[EVIDENCIA secundaria]**; 15%: **[NO VERIFICADO]** |
| Hong Kong (empresas residentes en HK) | 0% (HK no retiene dividendos) | 0% | — | [11] **[EVIDENCIA secundaria: KPMG y Jones Day]** |
| China continental (H-shares listadas en HK) | Normalmente 10% de la RPC | Tratado MX-China: 5% (requiere trámite, casi nunca se aplica con un broker) | — | **[NO VERIFICADO]** |
| Empresas de Caimán listadas en HK (Tencent, Alibaba…) | Generalmente 0% | — | Ver obligación informativa §4.3 | **[INTERPRETACIÓN]** |

- **Convenio México–Hong Kong:** sí existe. Se firmó el 18-06-2012 y el decreto promulgatorio salió en el DOF el 04-03-2013 [11][15]. **[EVIDENCIA secundaria]**
- **ETFs de EE.UU.:** sus distribuciones normalmente se tratan como dividendos de fuente EE.UU. (10% con W-8BEN). Las distribuciones de *capital gains* de los ETFs pueden tener otro tratamiento. **[NO VERIFICADO]**

### 3.4 Ejemplo de dividendo de EE.UU. (ilustrativo)

Supuestos: dividendo bruto 100 USD, TC DOF 18.50, tasa marginal 30%, W-8BEN entregado.

| Concepto | MXN |
|---|---|
| Dividendo bruto acumulable (100 × 18.50) | 1,850.00 |
| Retención EE.UU. 10% | 185.00 |
| ISR mexicano por acumulación (30%) | 555.00 |
| (−) Acreditamiento art. 5 | −185.00 |
| ISR mexicano neto por acumulación | 370.00 |
| 10% adicional definitivo (base bruta 1,850; si la base fuera el neto, 166.50) | 185.00 |
| **Carga total (EE.UU. + MX)** | **≈ 740 (≈ 40% del dividendo)** |

**[INTERPRETACIÓN]** Si no hay W-8BEN, EE.UU. retiene 555 (30%) y solo 185 son acreditables, así que la carga se dispara. Para una estrategia de días o semanas los dividendos son marginales, pero el sistema debe registrarlos.

---

## 4. Obligaciones formales

### 4.1 Declaración anual (art. 150 y art. 129 LISR) [1] **[EVIDENCIA]**
- **Obligatoria** si tuviste ganancias del art. 129 (se presenta junto con la anual, en abril) y/o ingresos acumulables por venta de acciones o dividendos extranjeros. Al ser asalariado, ya no aplica la excepción de "solo sueldo".
- El SAT **no te va a prellenar nada** del broker extranjero. Tú capturas ganancias, pérdidas, dividendos y retenciones.

### 4.2 Pagos durante el año

| Concepto | Pago | Fuente |
|---|---|---|
| Ganancias del art. 129 (10%) | No hay provisionales; se paga en la anual | [1] **[EVIDENCIA]** |
| Ganancias acumulables (acciones no SIC) | Posible provisional del 20% sobre el monto de la operación, en 15 días (art. 126) | [1] **[EVIDENCIA texto / INTERPRETACIÓN aplicación]** |
| Dividendos extranjeros: 10% adicional | A más tardar el día 17 del mes siguiente | [1] **[EVIDENCIA]** |
| Dividendos extranjeros: provisional del art. 145 | ¿Mensual con tarifa del art. 96? | [1] **[INTERPRETACIÓN]** |
| Intereses y ganancia cambiaria por saldo en USD en el broker | Se acumulan "conforme se devenguen" (art. 143 fr. IV, depósitos en el extranjero); las pérdidas cambiarias solo contra intereses, en 4 años | [1] **[EVIDENCIA texto / INTERPRETACIÓN aplicación]** |

> **Ganancia cambiaria del efectivo:** si dejas USD (o KRW/HKD) sin invertir en el broker, la ganancia cambiaria se trata como **interés** (arts. 8, 142 fr. II, 143 fr. IV) y se acumula conforme se devenga. **[INTERPRETACIÓN]** Conviene que el sistema no deje saldos grandes en divisa sin necesidad, o que por lo menos registre el saldo de efectivo en divisa al cierre de cada mes.

### 4.3 Cuentas en el extranjero, REFIPRE y territorios de la lista
- **No encontré** una obligación general tipo "FBAR" para que una persona física informe al SAT que tiene una cuenta en el extranjero. Lo que sí hay es la obligación de declarar los **ingresos** de esa cuenta. **[INTERPRETACIÓN]**
- **REFIPRE (arts. 176-178):** se considera REFIPRE el ingreso no gravado o gravado en el extranjero a menos del 75% del ISR mexicano, **obtenido a través de entidades extranjeras en las que participes** [1]. Una cuenta de corretaje a tu nombre en IBKR o Alpaca (EE.UU.) **no es una entidad ni una figura jurídica extranjera**, así que en principio **no es REFIPRE**, aunque EE.UU. no te cobre impuesto por las ganancias. **[INTERPRETACIÓN]**
- **Pero, territorios de la lista [1] [EVIDENCIA]:** el art. 178, segundo párrafo, obliga a presentar en **febrero** la declaración informativa del Título VI a quienes "generen ingresos de cualquier clase provenientes de alguno de los territorios señalados en las disposiciones transitorias". La lista (Art. Noveno transitorio, fr. XLII, LISR 2014) incluye **Hong Kong**, **Isla Caimán**, Macao, Puerto Rico, Islas Vírgenes Británicas, entre otros. No presentarla puede hacer que esos ingresos se traten como REFIPRE.
  - **[INTERPRETACIÓN, riesgo]** Los dividendos (y quizá las ganancias) de empresas constituidas en HK o Caimán, aunque coticen en HKEX o NYSE (BABA es de Caimán), podrían caer en este supuesto. No encontré una regla de la RMF 2026 que exima a las acciones cotizadas. **Pregunta para el contador.**
- **Fuente del ingreso:** los dividendos de una empresa estadounidense son de fuente EE.UU., no del país donde esté el broker.

### 4.4 RFC, e.firma y contabilidad
- Necesitas RFC activo y **e.firma** para presentar declaraciones con pagos. Conserva los estados de cuenta, el 1042-S y las confirmaciones de operación por el plazo del CFF (normalmente 5 años). **[EVIDENCIA parcial: el art. 129 exige tener los estados de cuenta a disposición]**

---

## 5. Regulación (CNBV, LMV, prevención de lavado)

### 5.1 ¿Es legal abrir cuenta en un broker extranjero?
- **LMV art. 9** (última reforma DOF 14-11-2025) [3] **[EVIDENCIA]**: la intermediación con valores inscritos en el RNV solo la pueden dar entidades autorizadas; "las actividades de intermediación con valores que se operen en el extranjero o emitidos conforme a leyes extranjeras, susceptibles de ser listados en el sistema internacional de cotizaciones [...] únicamente podrán proporcionarse a través de dicho sistema"; y "salvo lo señalado en los párrafos anteriores, **la compra y venta de valores podrá realizarse por cualquier persona**".
- **LMV art. 7:** para hacer **oferta pública** de valores en territorio nacional, los valores tienen que estar inscritos en el RNV.
- **[INTERPRETACIÓN]** Las restricciones son para **quien intermedia, ofrece o promueve en México**. Ningún artículo prohíbe al inversionista abrir cuenta por su cuenta con un broker extranjero (lo que se conoce como *reverse solicitation* o iniciativa propia del cliente). Por eso brokers como IBKR aceptan clientes mexicanos, pero no se anuncian ni "captan" formalmente en México. La consecuencia práctica es que **no tienes la protección de la CNBV ni de la CONDUSEF**: tu protección es la del país del broker (en EE.UU., SIPC y SEC/FINRA).
- **Alertas de la CNBV:** la CNBV publica avisos sobre entidades **no autorizadas** para captar o intermediar en México. Considera ilegal "ostentarse, promover, ofrecer, o prestar directa o indirectamente" servicios financieros reservados sin autorización [16]. **[EVIDENCIA secundaria]** Esas alertas apuntan sobre todo a fraudes y esquemas que captan dinero en México. Aun así, **revisa que el broker esté regulado en su país** (SEC/FINRA en EE.UU.; SFC en HK) **y que no aparezca en alertas de la CNBV o IOSCO**.
- **[NO VERIFICADO]** No confirmé si IBKR, Alpaca o sus filiales tienen algún registro u oficina de representación en México en 2026. Alpaca está enfocado sobre todo en su API para socios; **verifica que acepte residentes mexicanos como cuenta individual** (ver el doc 01).

### 5.2 Transferencias y prevención de lavado (PLD)
- **[INTERPRETACIÓN]** Fondear el broker implica una transferencia internacional (SWIFT en USD) o pasar por un servicio de remesas o divisas. Tu banco puede pedirte el **origen de los recursos** y el **propósito** (inversión). Con montos de 5,000–20,000 MXN no deberías tener problema, pero:
  - Usa siempre **cuentas a tu nombre** en ambos lados (el broker rechaza fondos de terceros).
  - Guarda los comprobantes de cada envío y retiro, con el **TC al que compraste los USD**. Te sirve para el art. 20 del CFF y para justificar ante el SAT que no son ingresos (discrepancia fiscal).
  - La comisión SWIFT y el *spread* cambiario pesan mucho con montos chicos. Considéralo en el doc 06 de costos.
- **[INTERPRETACIÓN]** SPEI es solo nacional. No llega directo a un broker extranjero, salvo que use un agente local de recepción. **[NO VERIFICADO]** si IBKR ofrece depósito en MXN vía SPEI en 2026.

### 5.3 Alternativa: brokers mexicanos con acceso al SIC
- Casas de bolsa mexicanas autorizadas por la CNBV (por ejemplo GBM, Actinver, Banorte, Monex, Kuspit, Bursanet; **verifica en el padrón de la CNBV**) dan acceso a acciones y ETFs de EE.UU. **vía SIC** **[INTERPRETACIÓN; padrón no consultado]**. Ventajas: 10% definitivo seguro (incluso en ETFs), constancia anual ya calculada, protección CNBV, depósitos por SPEI en pesos.
- Desventajas para este proyecto: **casi no hay acciones coreanas ni de HK en el SIC** (más bien ETFs como EWY, MCHI, FXI, KWEB, si están listados), hay poco o nada de **API para trading algorítmico**, horarios y liquidez limitados, y el costo por operación puede ser mayor. **[INTERPRETACIÓN / NO VERIFICADO caso por caso]**
- **Ojo con las apps mexicanas** que en realidad custodian en un broker de EE.UU.: fiscalmente serían "broker extranjero" y no te darían constancia mexicana. **[INTERPRETACIÓN]**

### 5.4 FATCA / CRS (intercambio automático)
- **CRS:** México aplica el Estándar Común de Reporte de la OCDE (**CFF art. 32-B Bis**, Anexo 25-Bis de la RMF) [14][17]. Las instituciones de países CRS (Irlanda, Reino Unido, HK, Canadá, Luxemburgo…) reportan **al SAT** las cuentas de residentes mexicanos: saldo, dividendos, intereses e ingresos brutos por ventas. **[EVIDENCIA secundaria]**
- **FATCA:** México y EE.UU. tienen un acuerdo intergubernamental (Anexo 25 de la RMF) [14]. **[INTERPRETACIÓN / NO VERIFICADO el detalle de reciprocidad]** EE.UU. **no** participa en CRS, pero con el acuerdo recíproco le manda al SAT información de cuentas de residentes mexicanos en instituciones de EE.UU. (sobre todo intereses y dividendos de fuente EE.UU.; la reciprocidad es más limitada que CRS).
- **¿Quién reporta?**
  - IBKR LLC (EE.UU.) o Alpaca Securities (EE.UU.) → IRS (1042-S) → SAT vía FATCA.
  - Si IBKR te asigna otra entidad (IB Ireland, IB Hong Kong, IB Canada, etc.) → la autoridad de ese país → SAT vía CRS.
- **Conclusión práctica:** asume que el SAT va a saber que tienes la cuenta y lo que cobras. Declara.

### 5.5 Sanciones de EE.UU. contra empresas chinas
- **EO 13959, modificada por la EO 14032 (2021); lista NS-CMIC de OFAC** [13] **[EVIDENCIA secundaria: despachos de EE.UU.]**: prohíbe a las **U.S. persons** comprar o vender valores cotizados de las empresas de la lista y sus derivados, ADRs y **fondos o ETFs que las contengan**. Para nuevas inclusiones hay 60 días de entrada en vigor y 365 días para desinvertir. Aplica por coincidencia **exacta de nombre**, sin regla del 50%.
- Kike **no es U.S. person** (no es ciudadano ni residente de EE.UU.), así que la prohibición no le aplica directamente. **Pero** un broker constituido en EE.UU. (IBKR LLC, Alpaca) **sí es U.S. person** y normalmente **bloquea esas órdenes** o fuerza la venta. **[INTERPRETACIÓN]**
- También existe el régimen de **inversión al exterior** (*Outbound Investment Rule*, del Tesoro, vigente desde 02-01-2025), enfocado en inversiones en semiconductores, cuántica e IA en China. En general excluye los valores cotizados en bolsa y también aplica solo a U.S. persons. **[NO VERIFICADO el estado en 2026, incluyendo posibles cambios por la ley NDAA]**
- **Implicación de diseño:** mantener una **lista negra** (NS-CMIC de OFAC, actualizable) y validar antes de mandar una orden. El estado actual de la lista se debe consultar directamente en ofac.treasury.gov.

### 5.6 Nota extra: impuesto sucesorio de EE.UU. (estate tax)
- **[INTERPRETACIÓN / NO VERIFICADO]** Los no residentes de EE.UU. que tienen acciones de EE.UU. pueden causar *estate tax* federal si mueren con más de **60,000 USD** en activos de EE.UU. México no tiene tratado sucesorio con EE.UU. Con montos chicos es irrelevante, pero conviene saberlo si el capital crece.

---

## 6. Ejemplo numérico: ganancia de 2,000 MXN (tramo marginal del 30%)

Supuestos: la ganancia ya está neta de comisiones y en pesos; factor INPC de 1 (operación de días); un solo año; no hay pérdidas previas. Las cifras son **ilustrativas**.

| Escenario | Régimen | ISR México | Notas |
|---|---|---|---|
| A. Casa de bolsa mexicana, acción o ETF de EE.UU. vía SIC | Art. 129, 10% definitivo | **200 MXN** | La casa de bolsa te da la constancia; pagas en la anual |
| B. IBKR, acción de EE.UU. **listada en el SIC** (p. ej. AAPL) | Art. 129 + criterio 37/ISR/N | **200 MXN** | Tú calculas con costo promedio y TC DOF; sin constancia |
| C. IBKR, **ETF** de EE.UU. listado en el SIC (p. ej. SPY) | ¿10% o acumulable? | **200 o 600 MXN** | Zona gris (§2.1 b3) |
| D. IBKR, acción **no SIC** (p. ej. Samsung en KRX, o una de HKEX) | Acumulable (arts. 119-122) | **600 MXN** (30%) | Más el posible provisional del art. 126: 20% del **monto vendido**. Si vendiste 15,000 MXN, son 3,000 MXN en 15 días (acreditables en la anual) |

**Diferencia:** con una tasa marginal del 30%, cada 1,000 MXN de ganancia en instrumentos no SIC te cuesta **200 MXN más** que en SIC (300 vs. 100). Si tu tasa marginal real es más baja (21.36%–23.52%, típica de sueldos medios), la diferencia baja a unos 114–135 MXN por cada 1,000.

**Pérdidas:** si en el escenario D pierdes 2,000 MXN, **no las puedes restar de tu sueldo** y no se cruzan con las ganancias del 10%. Es una asimetría importante para el trading frecuente: ganas y pagas a tasa progresiva, pierdes y el beneficio casi nunca se materializa. **[INTERPRETACIÓN con base en el art. 122]**

> Las tarifas del art. 152 vigentes para 2026 (y en qué ingreso empieza el 30%) **no las verifiqué** en esta sesión: revisa el Anexo 8 de la RMF 2026.

---

## 7. Implicaciones de diseño para el sistema (qué registrar)

El sistema tiene que generar un **libro fiscal** reproducible. Propuesta de datos mínimos:

### 7.1 Por instrumento (catálogo)
- `ticker`, `isin`, `bolsa` (NYSE/Nasdaq/KRX/HKEX), `moneda`.
- `pais_constitucion_emisor` (para detectar **HK, Caimán** y otros territorios de la lista → bandera de "declaración informativa del art. 178").
- `tipo` (acción / ETF / ADR / otro).
- `listado_sic` (bool) + `fecha_verificacion_sic` + evidencia (archivo o URL del listado BMV/BIVA).
- `regimen_fiscal_mx` = {`ART129_10`, `ART129_ETF_DUDOSO`, `ACUMULABLE_119`}, derivado de lo anterior.
- `bloqueado_ofac_nscmic` (bool) + fecha de la lista consultada.

### 7.2 Por operación (cada fill)
- Fecha y hora (en la zona horaria de la bolsa **y** en la de CDMX), fecha de liquidación.
- Broker y **entidad del broker** (IBKR LLC vs. IB Ireland, etc.) y número de cuenta.
- Lado (compra/venta), cantidad, precio, moneda.
- **Comisiones y fees** desglosados (comisión del broker, SEC fee, FINRA TAF, stamp duty de HK, impuesto de transacción de Corea, etc.).
- **TC FIX publicado en el DOF el día anterior** (USD/MXN) + fecha de publicación + fuente (API SIE de Banxico, serie SF43718 FIX, mapeada a la fecha de publicación en el DOF). **[INTERPRETACIÓN sobre la serie; verifica]**
- Para KRW/HKD: **equivalencia en USD de la tabla mensual de Banxico (DOF)** + TC USD/MXN.
- TC real al que compraste la divisa (si se puede), para la opción del art. 20 del CFF.
- Importe en MXN calculado (precio × cantidad × TC ± comisiones).

### 7.3 Estado derivado por emisora
- **Costo promedio de adquisición en MXN** (método del art. 129: monto pagado + comisiones / acciones compradas), número de acciones y fecha de cada compra (para el INPC).
- **INPC** mensual (INEGI) para calcular el factor (mínimo 1).
- Ganancia o pérdida por venta en MXN, separada por régimen.

### 7.4 Ingresos pasivos
- Dividendos: fecha de pago, bruto en divisa, **retención en origen** (monto y tasa), país de origen, TC DOF del día anterior, **10% adicional a pagar el día 17 del mes siguiente** (alerta automática).
- Intereses del broker y **saldo de efectivo en divisa al cierre de cada mes** (para la ganancia cambiaria).
- Retenciones de impuestos sobre ventas en el extranjero, si las hay.

### 7.5 Reportes que el sistema debe producir
1. **Resumen anual del art. 129** (ganancia o pérdida neta, pérdidas pendientes de años anteriores actualizadas, impuesto al 10%).
2. **Resumen anual del régimen acumulable** (ventas de instrumentos no SIC), con el detalle por operación y la **alerta de 15 días del art. 126** (si el contador dice que aplica).
3. **Dividendos por país** con el impuesto acreditable, topado a la tasa del tratado.
4. **Lista de ingresos de territorios de la lista** (HK, Caimán…) para la informativa de febrero.
5. Conciliación con los estados de cuenta del broker (Activity Statement de IBKR, 1042-S) y con los envíos y retiros bancarios.
6. Exportación CSV/Excel para el contador.

### 7.6 Reglas operativas recomendadas **[INTERPRETACIÓN]**
- **Preferir instrumentos con `regimen_fiscal_mx = ART129_10`** (acciones de EE.UU. listadas en el SIC) mientras no haya claridad sobre los ETFs y las acciones no SIC.
- Para exponerse a Corea o HK, considerar **ETFs de EE.UU. listados en el SIC** (EWY, FXI, MCHI…), aunque sigue la duda de los ETFs (§2.1 b3). Otra opción es operarlos vía casa de bolsa mexicana si el algoritmo lo permite.
- Bloquear la operación de emisores en la lista NS-CMIC.
- No dejar saldos grandes en divisa sin invertir.

---

## 8. Preguntas para el contador

1. ¿Me confirmas que puedo aplicar el **10% del art. 129 y el criterio 37/ISR/N** a acciones de EE.UU. listadas en el SIC que vendo en IBKR o Alpaca? ¿Qué evidencia del listado en el SIC debo guardar?
2. ¿Los **ETFs** extranjeros listados en el SIC, vendidos en un broker extranjero, entran al 10% (fr. II exige venta en bolsa mexicana) o se acumulan? ¿Y qué pasa con las distribuciones de los ETFs?
3. Para acciones **no SIC** (Corea, HK): ¿aplica el **pago provisional del 20% del art. 126** por cada venta? ¿Cómo lo manejan en la práctica con alta rotación? ¿Hay alguna regla de la RMF 2026 o del RLISR que lo facilite?
4. ¿Cómo calculo el **costo promedio del art. 129** con muchas compras y ventas de la misma emisora? ¿Se reinicia cuando la posición queda en cero? ¿Por broker o consolidado?
5. ¿Qué **tipo de cambio** uso: FIX del DOF del día anterior a la operación, TC de liquidación o TC al que compré los USD? ¿Uso fecha de concertación o de liquidación?
6. **Dividendos:** ¿la base del 10% adicional es el bruto o el neto de la retención? ¿Tengo que hacer **pagos provisionales mensuales (art. 145)** además del 10% del día 17? ¿El crédito del art. 5 aplica también contra el 10% adicional?
7. **Hong Kong / Caimán:** ¿tengo que presentar la **declaración informativa del art. 178** en febrero por dividendos o ganancias de empresas constituidas en territorios de la lista, aunque coticen en bolsa?
8. ¿Hay **ganancia cambiaria acumulable** por el efectivo en USD en el broker (art. 143 fr. IV)? ¿Cómo la calculo?
9. ¿Puedo compensar pérdidas del régimen del 10% con ganancias del acumulable, o al revés? ¿Pérdidas contra dividendos?
10. ¿Qué pasa si el broker me retiene 30% en EE.UU. o 22% en Corea por error? ¿Cómo recupero el exceso?
11. ¿Me conviene más operar las acciones de EE.UU. vía casa de bolsa mexicana (SIC) por simplicidad fiscal, aunque pierda la API?
12. Tarifa del art. 152 vigente para 2026 y si con mis ingresos estoy en el 30% o en un tramo menor.

---

## 9. Fuentes (consultadas el 2026-10-21)

**Oficiales**
1. Cámara de Diputados. *Ley del Impuesto sobre la Renta*, texto vigente, última reforma DOF 01-04-2024 (arts. 5, 8, 119-129, 133-136, 142-145, 176-178, Art. Noveno transitorio fr. XLII). https://www.diputados.gob.mx/LeyesBiblio/pdf/LISR.pdf **[EVIDENCIA]**
2. Cámara de Diputados. *Código Fiscal de la Federación*, última reforma DOF 09-04-2026 (arts. 16-C y 20). https://www.diputados.gob.mx/LeyesBiblio/pdf/CFF.pdf **[EVIDENCIA]**
3. Cámara de Diputados. *Ley del Mercado de Valores*, última reforma DOF 14-11-2025 (arts. 7, 8 y 9). https://www.diputados.gob.mx/LeyesBiblio/pdf/LMV.pdf **[EVIDENCIA]**
4. SAT. Criterio normativo **37/ISR/N** "Acciones emitidas por sociedades extranjeras cotizadas en bolsas de valores concesionadas" (antecedente 46/2014/ISR). https://wwwmat.sat.gob.mx/articulo/50782/criterio-46/isr/n **[EVIDENCIA]**
5. IRS. *Tax Treaty Table 1*, Rev. May 2023 (México: dividendos 10% general / 5% directo, art. 10(2) / 2PII; tasa estatutoria 30%). https://www.irs.gov/pub/irs-lbi/tax-treaty-table-1.pdf **[EVIDENCIA]**
6. IRS. *About Form W-8BEN*. https://www.irs.gov/forms-pubs/about-form-w-8-ben (no la abrí en esta sesión; la vigencia de 3 años es conocimiento general) **[NO VERIFICADO en sesión]**
9. CEFP (Cámara de Diputados). Nota sobre la LIF 2026, retención anual sobre intereses del 0.90%. https://www.cefp.gob.mx/publicaciones/nota/2025/notacefp1472025.pdf **[EVIDENCIA secundaria oficial]**
14. SAT. Anexo 25 de la RMF 2024 (FATCA / art. 32-B Bis CFF). https://www.sat.gob.mx/minisitio/NormatividadRMFyRGCE/documentos2024/rmf/anexos/Anexo_25_RMF2024-22012024.pdf **[EVIDENCIA; versión 2024]**
15. Gobierno de Hong Kong, IRD. Anexo del comunicado de prensa sobre los convenios de doble imposición (incluye México). https://www.ird.gov.hk/eng/pdf/press_121019_annex.pdf **[EVIDENCIA secundaria]**

**Interpretación o secundarias**
7. KPMG México. *Flash: Resolución Miscelánea Fiscal 2026* (publicada en el DOF el 28-12-2025). https://kpmg.com/mx/es/tendencias/2025/12/flash-resolucion-miscelanea-fiscal-2026.html **[INTERPRETACIÓN]**
8. IDC Online. *RMISC 2026: SAT oficializa la primera modificación del año* (DOF 09-07-2026). https://idconline.mx/fiscal-contable/2026/07/10/rmisc-2026-sat-oficializa-la-primera-modificacion-del-ano **[secundaria]**
10. IDC Online. *Paquete Económico 2027: bajaría tasa de retención sobre intereses* (propuesta de 0.68%, 14-10-2026). https://idconline.mx/fiscal-contable/2026/10/14/paquete-economico-2027-bajaria-tasa-de-retencion-sobre-intereses **[secundaria; es propuesta]**
11. KPMG. *Tax alert* sobre el convenio México–Hong Kong (dividendos 0%). https://assets.kpmg.com/content/dam/kpmg/pdf/2012/06/tax-alert-1206-13.pdf ; Jones Day. *New Tax Treaties between Mexico and Hong Kong and Qatar* (2013). https://www.jonesday.com/en/insights/2013/05/new-tax-treaties-between-mexico-and-hong-kong-and-qatar **[INTERPRETACIÓN]**
12. Clearstream. *Equities: Double Taxation Treaties concluded by South Korea and currently in force* (retención default del 22%). https://clearstream.com/clearstream-en/res-library/tax-announcements/equities-double-taxation-treaties-concluded-by-south-korea-and-currently-in-force-1281314 **[secundaria]**
13. Skadden. *US Amends Sanctions Targeting Investments in Securities of Chinese Companies* (EO 14032, 2021). https://www.skadden.com/insights/publications/2021/06/us-amends-sanctions ; lista vigente: OFAC, NS-CMIC List (https://ofac.treasury.gov/, no consultada en sesión) **[INTERPRETACIÓN]**
16. Milenio. *Alerta CNBV: Capital Smart Business sin permisos para operar* (cita el criterio de la CNBV sobre servicios reservados). https://www.milenio.com/negocios/alerta-cnbv-capital-smart-business-permisos-operar ; La Razón (2021). https://www.razon.com.mx/negocios/2021/11/18/cnbv-alerta-que-la-firma-aras-no-esta-autorizada-para-operar-en-mexico/ ; listado oficial: https://www.gob.mx/cnbv **[secundaria]**
17. EY México. *Tax Flash: actividades FATCA/CRS*. https://www.ey.com/content/dam/ey-unified-site/ey-com/es-mx/technical/tax/documents/ey-tax-flash-actividades-facta-crs.pdf **[INTERPRETACIÓN]**
18. El Conta. *Régimen de ganancias de capital de personas físicas: consideraciones generales* (las acciones del SIC caen en el art. 129). https://elconta.mx/regimen-ganancias-capital-personas-fisicas-consideraciones-generales/ **[INTERPRETACIÓN]**

---

## 10. Incertidumbres abiertas (resumen)

- Si el 10% aplica a **ETFs** vendidos en un broker extranjero.
- Si el **provisional del 20% del art. 126** aplica a cada venta de acciones no SIC.
- La base del **10% adicional** sobre dividendos y si aplican los provisionales del art. 145.
- El alcance de la **informativa del art. 178** para acciones de empresas de HK o Caimán que cotizan en bolsa.
- La **tasa del tratado México–Corea** sobre dividendos (¿15%?) y el procedimiento para obtenerla con IBKR.
- La vigencia del criterio 37/ISR/N en el **Anexo 7 de la RMF 2026** y si la Primera Modificación (09-07-2026) tocó algo relevante (no lo revisé).
- Si IBKR o Alpaca aceptan residentes mexicanos en 2026 y qué entidad asignan (esto define FATCA vs. CRS).
