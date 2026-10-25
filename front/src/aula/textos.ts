// Textos estáticos del Aula (F13). Educativos, no asesoría. Cada bloque dice de qué dato sale lo que se ve;
// las cifras concretas en pantalla las publica cada panel (useCitas) y el Aula las cita con su origen.
// Cuando llegue el tutor con LLM, estos textos se vuelven su contexto base: solo datos del sistema, con cita.
//
// Estructura (lo que pidió Kike, 2026-10-22): qué muestra · por qué importa · qué medimos (ganancia y riesgo) ·
// qué te sugiero observar A TI (lo que un humano capta mejor que el modelo). Cada sugerencia se puede anotar en la
// Bitácora (F14) con un clic: así la intuición entra a la rueda por la misma puerta que todo (pre-registro).

export interface TextoAula {
  titulo: string;
  queMuestra: string;
  porQueImporta: string;
  /** Qué ganancia o qué riesgo estamos midiendo con esta vista. */
  queMedimos: string;
  /** Sugerencias para que Kike observe (alimentan la Bitácora). */
  observaTu: string[];
  comoLeerlo: string[];
  deDondeSale: string[];
  ojo?: string;
}

const SIMULADO = 'Revisa la etiqueta de cada panel: «✓ real» = precios en USD al CIERRE del día indicado (no es tiempo real); «◆ SIMULADO» = índice base 100 inventado (100 = primera sesión), no un precio en USD.';

export const TEXTOS_AULA: Record<string, TextoAula> = {
  mercado: {
    titulo: 'Mercado: el universo por anillo y capa',
    queMuestra: 'La lista de instrumentos de la cadena de la IA, su nivel y variación del día, y las velas del ticker activo.',
    porQueImporta: 'Es el mapa de lo que el sistema puede tocar: el núcleo se opera, la periferia solo se observa y el contexto sirve de control.',
    queMedimos: 'Variación del día por instrumento y por capa. Todavía no es ganancia: es el insumo de las señales y del riesgo.',
    observaTu: [
      '¿Hay una capa entera moviéndose junta? Suele ser un evento común (p. ej. un dato de TSMC), no noticias de cada empresa.',
      '¿Algún nombre del núcleo se mueve contra su capa? Anótalo: puede ser noticia propia o un rezagado.',
    ],
    comoLeerlo: [
      'Cada vela resume un día: verde si cerró arriba de donde abrió, roja si abajo; las mechas marcan máximo y mínimo. Las barras de abajo son el volumen.',
      '"Variación media por capa" te dice qué eslabón se movió más hoy.',
      SIMULADO,
    ],
    deDondeSale: ['Lista: docs/universo-ia-v0.csv (184 tickers) + SPCX y dos privadas (FUNCIONAL §6.5).', 'Velas: datos/velas/*.json (REALES al cierre diario, ajustadas por splits; scripts/front/exportar.py) o, si no hay exportación, mock/velas/*.json (SINTÉTICAS). Después: DynamoDB (día en curso) + gold (histórico).'],
    ojo: 'La lista curada tiene sesgo de selección (se armó sabiendo quién resultó ser "IA"): sirve hacia adelante, no para backtests.',
  },
  mapa: {
    titulo: 'Mapa de calor: dónde pegó el día',
    queMuestra: 'Cada cuadro es un instrumento agrupado por capa. Tamaño = liquidez diaria aproximada (raíz); color = variación del día (rojo baja, gris plano, verde sube; satura en ±3 %).',
    porQueImporta: 'En un vistazo ves si el día fue de toda la cadena, de una capa o de un solo nombre. Esa diferencia es la tesis H-IA: un evento que viaja por la cadena.',
    queMedimos: 'Amplitud del movimiento (cuántos suben vs bajan) y concentración por capa. Riesgo: si todo se pinta del mismo color, la diversificación entre capas no te protege.',
    observaTu: [
      'Busca cuadros grises en medio de una capa verde o roja: ¿quién NO reaccionó? Un rezagado puede alcanzar a su capa mañana… o no. Eso se prueba.',
      'Compara un cuadro chico (poco líquido) que se movió fuerte contra los grandes de su capa: ¿lo arrastró un líder?',
      '¿El color de una capa contradice la noticia del día? (p. ej. buena noticia y capa roja). Anota tu lectura.',
    ],
    comoLeerlo: ['Clic en un cuadro → ficha con su gráfica. El encabezado de cada grupo trae la variación media de la capa.', SIMULADO],
    deDondeSale: ['datos/universo.json (real: variaciones 1d/1s/1m/3m/12m y liquidez de 20 sesiones) o mock/universo.json (sintético, solo el día).', 'Algoritmo: treemap "squarified" (src/lib/treemap.ts).'],
  },
  ficha: {
    titulo: 'Ficha y gráfica rica',
    queMuestra: 'Velas, volumen, medias de 20/50/200 sesiones, las marcas de señales del modelo sobre las velas, y abajo la fuerza relativa contra SPY y contra el ETF de su capa. A la derecha, quién es (capa, anillo, SIC), su rango de 52 semanas, su volumen y sus relaciones en el grafo.',
    porQueImporta: 'La fuerza relativa separa "subió porque subió todo" de "subió más que su capa". Solo lo segundo es información del eslabón; lo primero es mercado (beta).',
    queMedimos: 'Ganancia relativa (fuerza relativa > 100 = le gana a la referencia) y riesgo de concentración: si la empresa sube solo cuando sube SMH, no diversifica nada.',
    observaTu: [
      'Mira las marcas del modelo sobre las velas: ¿la señal llegó tarde, a tiempo o en un pico? Tu ojo detecta esto antes que una métrica.',
      '¿La fuerza relativa vs el ETF de su capa va en sentido contrario a la de SPY? Eso es lo propio de la empresa.',
      '¿Volumen inusual (≥ 1.8×) sin noticia en la ficha? Anótalo con fecha: es candidato a evento que aún no tenemos.',
    ],
    comoLeerlo: [
      'MA20 (azul) es la tendencia corta, MA50 (ámbar) la media y MA200 (blanca) la larga. Precio arriba de la 200 = tendencia larga alcista.',
      'Flecha verde = la estrategia pidió subir; roja = bajar; cuadro ámbar = el gestor de riesgo la rechazó.',
      SIMULADO,
    ],
    deDondeSale: ['datos/velas/*.json (REALES al cierre diario, ajustadas por splits; scripts/front/exportar.py) o, si no hay exportación, mock/velas/*.json (SINTÉTICAS). Señales: mock/senales.json (SIMULADAS; sobre precios reales no se pintan).', 'Relaciones: mock/grafo.json (investigacion/12 §C.3). Hipótesis: mock/laboratorio.json.'],
    ojo: 'Las marcas no son señales reales: hoy no corre ninguna estrategia con datos reales ni hay paper.',
  },
  vigilancia: {
    titulo: 'Vigilancia: tu lista',
    queMuestra: 'Los tickers que tú eliges con su mini-gráfica de 60 sesiones, nivel, variación del día y de 20 sesiones, y volumen contra su promedio.',
    porQueImporta: 'Es tu "radar" personal: los nombres donde crees que algo va a pasar. Tu lista es una hipótesis implícita; conviene hacerla explícita.',
    queMedimos: 'Tendencia corta (20 d), anomalía de volumen y posición en el rango. Riesgo: muchos nombres de la misma capa en la lista = una sola apuesta.',
    observaTu: [
      '¿Por qué está cada nombre en tu lista? Escríbelo: "vigilo X porque creo que Y" ya es una hipótesis refutable.',
      'Fíjate en las mini-gráficas que se parecen mucho: probablemente son la misma apuesta repetida.',
    ],
    comoLeerlo: ['La mini-gráfica es verde si el último cierre está arriba del de hace 60 sesiones. Clic en una fila → ficha.', SIMULADO],
    deDondeSale: ['Lista en localStorage (eslabon.vigilancia.v1). Series: datos/velas/*.json (REALES al cierre diario, ajustadas por splits; scripts/front/exportar.py) o, si no hay exportación, mock/velas/*.json (SINTÉTICAS).'],
  },
  quemovio: {
    titulo: 'Qué movió hoy: evento → reacción → camino',
    queMuestra: 'Los eventos del día pegados a las empresas que reaccionaron, por qué camino les llegó (arista del grafo, misma capa, ETF) y quiénes no se movieron.',
    porQueImporta: 'Es literalmente la tesis H-IA: los eventos de la cadena anticipan movimientos de otros eslabones. Aquí ves la reacción del mismo día; la ventaja estaría en lo que reacciona DESPUÉS.',
    queMedimos: 'Reacción del día (variación) de origen y contrapartes. A futuro: retorno anormal acumulado (CAR +1…+5) contra mercado y capa, que es lo que mide H-IA1/H-IA3.',
    observaTu: [
      'Los "rezagados" (misma capa, casi sin movimiento) son lo más valioso para ti: anota cuáles crees que reaccionan mañana y por qué.',
      '¿La reacción fue proporcional a la noticia? Una sobrerreacción del origen y nada en sus clientes es otra historia que una reacción en cadena.',
      '¿El evento salió antes de la apertura o después del cierre? Cambia qué día debió reaccionar cada quien.',
    ],
    comoLeerlo: ['Ámbar = origen. Verde/rojo = reaccionó subiendo/bajando. Gris tenue = no participa. Si el origen no está en el grafo curado, la reacción viaja "por la capa".'],
    deDondeSale: ['mock/eventos.json: eventos INVENTADOS cuyos choques están metidos en las velas sintéticas. Las aristas sí vienen de investigacion/12 §C.3.'],
    ojo: 'Mismo día ≠ ventaja: lo que ya reaccionó hoy no se puede capturar. Lo que importa es la reacción posterior, medida fuera de muestra.',
  },
  grafo: {
    titulo: 'Grafo: quién le vende a quién',
    queMuestra: 'Empresas agrupadas en columnas por capa (de proveedor a comprador) y sus contratos o relaciones. La flecha va de quien vende a quien compra.',
    porQueImporta: 'Si un evento viaja por la cadena, viaja por estas aristas. Un nodo con muchos clientes es un punto de contagio; uno con un solo cliente grande es frágil.',
    queMedimos: 'Exposición de red: cuántos proveedores y clientes directos tiene cada nodo, y qué se sabía en cada fecha (point-in-time). Riesgo: concentración en un cliente.',
    observaTu: [
      'Selecciona un nodo y mira su cadena aguas arriba (azul) y aguas abajo (cian): ¿hay un proveedor del que dependen muchos?',
      '¿Falta una arista que tú conoces? Anótala con su fuente: el grafo curado tiene tope (~40) y debe crecer con evidencia.',
      'Mueve la fecha: ¿qué relación existía antes de un movimiento grande que recuerdes?',
    ],
    comoLeerlo: ['Línea continua = documento oficial (E); punteada = prensa o memoria (NV). Cuadro = no cotiza. Borde ámbar = |var. día| ≥ 3 %.', 'Rueda = zoom; arrastra el fondo para moverte; ⤢ ajusta.'],
    deDondeSale: ['Aristas: docs/investigacion/12-ecosistema-ia.md §C.3 (fila, fuente y etiqueta en el detalle).', 'Variación del día: datos/universo.json (real, al cierre) o mock/universo.json (sintética). Eventos: SIMULADOS.'],
    ojo: 'Las aristas curadas tienen tope (~40) y cada una debe traer fuente, fecha y la hipótesis que la pide.',
  },
  correlacion: {
    titulo: 'Correlación entre capas',
    queMuestra: 'Qué tanto se mueven juntas las capas de la cadena (índice equiponderado de cada una), en la ventana que elijas.',
    porQueImporta: 'Si todas las capas están muy correlacionadas, tener "un poco de cada una" es la misma apuesta. Por eso existe el tope por tema de 60 % y el tope de correlación vs SMH de 0.85.',
    queMedimos: 'Riesgo de diversificación falsa: correlación media y los pares más juntos o más independientes.',
    observaTu: [
      'Compara la ventana de 20 sesiones contra la de 250: si la correlación corta se dispara, el mercado está tratando todo como "IA" (régimen de manada).',
      '¿Qué capa se queda independiente (p. ej. agua o energía regulada)? Es candidata a diversificador real dentro del tema.',
    ],
    comoLeerlo: ['Azul = se mueven juntas (+1), gris = sin relación (0), rojo = en contra (−1). Pasa el mouse para ver el par.'],
    deDondeSale: ['datos/capas.json (índices equiponderados del núcleo P0 sobre precios reales) o mock/capas.json (sintéticos). Cálculo: src/lib/series.ts (Pearson sobre retornos diarios).'],
  },
  senales: {
    titulo: 'Señales y decisiones',
    queMuestra: 'Lo que pidió cada estrategia (peso objetivo) y lo que dejó pasar el gestor de riesgo (peso final), con el porqué de ambos.',
    porQueImporta: 'El gestor de riesgo va antes que cualquier modelo (regla dura 3): aquí ves cuánto "quería" el modelo y cuánto le dejaron.',
    queMedimos: 'Riesgo evitado (recortes y rechazos) y fricción: si el gestor recorta casi todo, la estrategia y los topes no están alineados.',
    observaTu: ['¿Los rechazos se repiten por el mismo motivo? Eso dice más de la estrategia que de los topes.', '¿El modelo persigue lo que ya subió? Compara con la gráfica rica.'],
    comoLeerlo: ['Aprobada: pasa igual. Recortada: pasa más chica. Rechazada: no pasa.', 'El motivo usa el mismo texto que src/eslabon/riesgo/gestor.py.'],
    deDondeSale: ['mock/senales.json (SIMULADO). En real: DynamoDB + bitácora de decisiones.'],
  },
  posiciones: {
    titulo: 'Posiciones y resultado (paper)',
    queMuestra: 'La cartera de práctica, su ganancia o pérdida y la comparación contra SPY.',
    porQueImporta: 'La única pregunta que importa al final: ¿le ganamos a SPY neto de costos e impuestos, fuera de muestra y durante meses?',
    queMedimos: 'Ganancia: PnL del día y acumulado, exceso vs SPY. Riesgo: peso por posición contra sus topes.',
    observaTu: ['Ganarle a SPY unas semanas no prueba nada: anota cuándo crees que la diferencia es suerte y cuándo no.'],
    comoLeerlo: ['Ambas líneas empiezan en 100: si la cian va arriba de la gris, la cartera le gana a SPY.', 'Peso = valor de la posición / capital total.'],
    deDondeSale: ['mock/posiciones.json (SIMULADO, capital ficticio de 10,000 USD). En real: broker paper vía adaptador + DynamoDB.'],
    ojo: 'Aquí no hay botones de operar. Es solo lectura.',
  },
  riesgo: {
    titulo: 'Riesgo: cuánto pesa cada apuesta',
    queMuestra: 'La exposición al tema "cadena IA" y a cada capa contra sus topes, la pérdida del día, el drawdown, la correlación con SMH y el kill switch.',
    porQueImporta: 'Todo el programa apuesta a un solo tema; un día tipo DeepSeek pega a todas las capas a la vez. Los topes existen para sobrevivir a ese día.',
    queMedimos: 'Riesgo: exposición vs topes (60 % tema, 25 % capa), pérdida del día (tope 2 %), drawdown (10 % pausa, 15 % fin) y correlación 60 d vs SMH (tope 0.85).',
    observaTu: ['¿Alguna capa vive pegada a su tope? Pregúntate si es la estrategia o el mercado el que la empuja ahí.', '¿El interruptor de burbuja (H-IA5) se acerca a su umbral? Anota qué ves en el mercado ese día.'],
    comoLeerlo: ['La línea blanca de cada barra es el tope. ▲ = ≥ 90 % del tope, ■ = lo rebasa.', 'El kill switch detiene todo lo nuevo. Aquí solo cambia un estado simulado y pide motivo.'],
    deDondeSale: ['mock/riesgo.json, calculado sobre la cartera simulada.', 'Topes: ARQUITECTURA-NUBE §7.1 (src/eslabon/riesgo/parametros.py).'],
  },
  laboratorio: {
    titulo: 'Laboratorio: ¿suerte o ventaja?',
    queMuestra: 'Las hipótesis, en qué paso de la rueda van, cuántos intentos llevan y la vara del "Sharpe mínimo por suerte". Ninguna tiene corrida real todavía: por eso Sharpe, DSR, PBO y veredicto dicen "sin corrida".',
    porQueImporta: 'Si pruebas muchas variantes, alguna saldrá bonita por azar. La vara crece con el número de intentos: es la defensa contra engañarnos.',
    queMedimos: 'Ganancia ajustada por riesgo (Sharpe) contra la que daría la pura suerte con N intentos y T sesiones; DSR y PBO cuando haya corridas.',
    observaTu: ['Antes de que haya resultados, escribe qué Sharpe esperas de cada hipótesis y por qué: así luego no te autoengañas.'],
    comoLeerlo: ['Más intentos (N) suben la vara; más historia (T) la bajan. N y T hoy son valores de ejemplo.', 'DSR alto y PBO bajo es lo que se busca. El veredicto es propuesta: solo Kike cierra una familia.'],
    deDondeSale: ['mock/laboratorio.json (sin corridas).', 'Fórmula: src/lib/estadistica.ts (Bailey y López de Prado 2014).'],
  },
  operacion: {
    titulo: 'Datos y operación',
    queMuestra: 'Si cada pipeline corrió, cuándo fue la última ingesta, y cuánto llevamos gastado en AWS contra el tope de 50 USD/mes.',
    porQueImporta: 'Sin datos frescos el gestor rechaza todo (regla de datos frescos) y sin tope de gasto el laboratorio se come el presupuesto.',
    queMedimos: 'Riesgo operativo: frescura de datos y gasto del mes contra el tope.',
    observaTu: ['¿Algún pipeline lleva días "pendiente"? Dime qué te falta darme (llave, correo) para destrabarlo.'],
    comoLeerlo: ['Pendiente = todavía no existe o espera algo de Kike. Retrasado = corrió tarde o tiene cola.', 'Alertas al 50/80/100 % y freno automático al 120 % (solo sobre roles de Eslabón).'],
    deDondeSale: ['mock/operacion.json (SIMULADO). En real: Step Functions, tabla ops y Cost Explorer (etiqueta proyecto=eslabon).'],
  },
  conocimiento: {
    titulo: 'Conocimiento: ¿qué se sabía de X el día T?',
    queMuestra: 'Documentos y eventos que mencionan lo que buscas, publicados a más tardar el día que elijas.',
    porQueImporta: 'Usar algo que todavía no se sabía (look-ahead) es la forma más fácil de inventar una ventaja que no existe.',
    queMedimos: 'Honestidad del dato: cuándo pasó vs cuándo se supo.',
    observaTu: ['Busca un evento que recuerdes y revisa cuándo se supo realmente: ¿antes o después del movimiento?'],
    comoLeerlo: ['Cada documento tiene dos fechas: cuándo pasó y cuándo se supo. Solo cuenta lo que ya se sabía.', 'EVIDENCIA = documento oficial; NO VERIFICADO = prensa o memoria; SIMULADO = inventado para la UI.'],
    deDondeSale: ['mock/conocimiento.json: aristas de investigacion/12 §C.3 + eventos sintéticos. En real: S3 Vectors + kn_* con published_at.'],
  },
  bitacora: {
    titulo: 'Bitácora de Kike',
    queMuestra: 'Tus observaciones con fecha. Cada una es candidata a hipótesis.',
    porQueImporta: 'Tu intuición vale tanto como la del modelo, pero entra por la misma puerta: pre-registro y validación (F14).',
    queMedimos: 'Nada todavía: aquí se guarda lo que luego se mide.',
    observaTu: ['Mientras más concreto ("los de enfriamiento reaccionan un día después que NVDA"), más fácil volverlo hipótesis refutable.'],
    comoLeerlo: ['Exporta el JSON y pásalo a la rueda: pre-registro antes de tocar datos. Nada se borra: una nota se marca como descartada.'],
    deDondeSale: ['localStorage de este navegador (clave eslabon.bitacora.v1).'],
  },
  muro: {
    titulo: 'Modo muro: la cadena completa de un vistazo',
    queMuestra: 'Mapa de calor y vigilancia a la izquierda; gráfica rica y ficha del ticker activo al centro; riesgo, grafo con propagación y qué movió hoy a la derecha.',
    porQueImporta: 'El ojo humano encuentra patrones entre paneles (un color en el mapa + una arista en el grafo + una marca en la gráfica) que ningún panel solo muestra.',
    queMedimos: 'Todo a la vez: movimiento del día, ganancia relativa del activo, propagación por la cadena y exposición contra topes.',
    observaTu: [
      'Haz clic en un cuadro del mapa y mira si su nodo se ilumina en el grafo: ¿la reacción viajó por una arista o por la capa?',
      'Cuando algo te llame la atención, anótalo de inmediato en la bitácora: la hora y el contexto se pierden rápido.',
    ],
    comoLeerlo: ['Pasa el mouse sobre un panel y esta guía te explica ese panel. Sin interacción, la guía rota sola.', 'M o Esc sale del muro. A pausa o reanuda la rotación.'],
    deDondeSale: ['Los mismos datos de cada panel: precios reales al cierre (ClienteArchivos → datos/) y lo demás SIMULADO (ClienteSimulado → mock/), cada panel con su etiqueta.'],
  },
};
