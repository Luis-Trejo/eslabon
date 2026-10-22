// Textos estáticos del Aula (F13). Educativos, no asesoría. Cada bloque dice de qué dato sale lo que se ve;
// las cifras concretas en pantalla las publica cada panel (useCitas) y el Aula las cita con su origen.
// Cuando llegue el tutor con LLM, estos textos se vuelven su contexto base: solo datos del sistema, con cita.

export interface TextoAula {
  titulo: string;
  queVes: string;
  comoLeerlo: string[];
  deDondeSale: string[];
  ojo?: string;
}

export const TEXTOS_AULA: Record<string, TextoAula> = {
  mercado: {
    titulo: 'Mercado: el universo por anillo y capa',
    queVes: 'La lista de instrumentos de la cadena de la IA, su último precio y su variación del día, y las velas diarias del que elijas.',
    comoLeerlo: [
      'El anillo dice qué se le permite hacer a un nodo: el núcleo se opera, la periferia solo se observa y el contexto sirve de control (SPY, QQQ, SMH, XLU, GRID).',
      'Cada vela resume un día: cuerpo verde si cerró arriba de donde abrió, rojo si abajo; las mechas marcan el máximo y el mínimo. Las barras de abajo son el volumen.',
      '"Variación media por capa" te dice qué eslabón se movió más hoy; una capa entera moviéndose junta suele ser un evento común (p. ej. un dato de TSMC), no noticias de cada empresa.',
    ],
    deDondeSale: [
      'Lista: docs/universo-ia-v0.csv (184 tickers) + SPCX y dos privadas (FUNCIONAL §6.5).',
      'Precios y velas: mock/velas/*.json, SINTÉTICOS. En real: DynamoDB (día en curso) + gold (histórico).',
    ],
    ojo: 'La lista curada tiene sesgo de selección (se armó sabiendo quién resultó ser "IA"): sirve hacia adelante, no para backtests.',
  },
  grafo: {
    titulo: 'Grafo: quién le vende a quién',
    queVes: 'Empresas (nodos) y contratos o relaciones (aristas). La flecha va de quien vende a quien compra.',
    comoLeerlo: [
      'Mueve la fecha para ver qué se sabía ese día: una arista solo existe a partir de que se publicó (point-in-time).',
      'Línea continua = respaldada por documento oficial (8-K, 6-K, 10-K o comunicado, etiqueta E). Punteada = prensa o memoria (NV).',
      'Borde ámbar = el nodo se movió ≥ 3 % hoy: es "dónde pegó" el día. Si varios nodos conectados pegan juntos, esa es la propagación que estudia H-IA3.',
    ],
    deDondeSale: ['Aristas: docs/investigacion/12-ecosistema-ia.md §C.3 (fila, fuente y etiqueta en el detalle).', 'Variación del día: mock/universo.json (SINTÉTICA).'],
    ojo: 'Las aristas curadas tienen tope (~40) y cada una debe traer fuente, fecha y la hipótesis que la pide.',
  },
  senales: {
    titulo: 'Señales y decisiones',
    queVes: 'Lo que pidió cada estrategia (peso objetivo) y lo que dejó pasar el gestor de riesgo (peso final), con el porqué de ambos.',
    comoLeerlo: [
      'Aprobada: pasa igual. Recortada: pasa, pero más chica (un tope la limitó). Rechazada: no pasa.',
      'El motivo del gestor usa el mismo texto que la librería real (src/eslabon/riesgo/gestor.py): "tope por capa X: 18.00% -> 16.00%".',
      'H-IA5 no es estrategia: es un filtro del gestor que puede bajar el tope por tema (su estado está en el panel Riesgo).',
    ],
    deDondeSale: ['mock/senales.json (SIMULADO). En real: DynamoDB + bitácora de decisiones.'],
  },
  posiciones: {
    titulo: 'Posiciones y resultado (paper)',
    queVes: 'La cartera de práctica, su ganancia o pérdida y la comparación contra SPY.',
    comoLeerlo: [
      'Ambas líneas empiezan en 100: si la azul va arriba de la gris, la cartera le gana a SPY en ese periodo.',
      'Ganarle a SPY unas semanas no prueba nada: la evidencia es fuera de muestra, neta de costos e impuestos, y durante meses.',
      'Peso = valor de la posición / capital total.',
    ],
    deDondeSale: ['mock/posiciones.json (SIMULADO, capital ficticio de 10,000 USD). En real: broker paper vía adaptador + DynamoDB.'],
    ojo: 'Aquí no hay botones de operar. Es solo lectura.',
  },
  riesgo: {
    titulo: 'Riesgo: cuánto pesa cada apuesta',
    queVes: 'La exposición al tema "cadena IA" y a cada capa contra sus topes, la pérdida del día, el drawdown, la correlación con SMH y el kill switch.',
    comoLeerlo: [
      'Tope por tema 60 %: todo el programa apuesta a un solo tema; un día tipo DeepSeek pega a todas las capas a la vez.',
      'Tope por capa 25 %: ninguna capa sola (p. ej. semis) puede dominar.',
      'Drawdown = caída desde el máximo. 10 % pausa y revisión; 15 % fin del experimento real.',
      'El kill switch detiene todo lo nuevo. Aquí solo cambia un estado simulado y pide motivo.',
    ],
    deDondeSale: ['mock/riesgo.json, calculado sobre la cartera simulada.', 'Topes: ARQUITECTURA-NUBE §7.1 (parámetros en src/eslabon/riesgo/parametros.py).'],
  },
  laboratorio: {
    titulo: 'Laboratorio: ¿suerte o ventaja?',
    queVes: 'Las hipótesis, en qué paso de la rueda van, cuántos intentos llevan y si su Sharpe supera lo que daría la pura suerte.',
    comoLeerlo: [
      'Si pruebas muchas variantes, alguna saldrá bonita por azar. El "Sharpe mínimo por suerte" es el mejor Sharpe esperado entre N intentos sin ventaja real.',
      'Más intentos (N) suben la vara; más historia (T) la bajan.',
      'DSR alto y PBO bajo es lo que se busca. El veredicto es una propuesta: solo Kike cierra una familia.',
    ],
    deDondeSale: ['mock/laboratorio.json (cifras SIMULADAS).', 'Fórmula: src/lib/estadistica.ts (Bailey y López de Prado 2014).'],
  },
  operacion: {
    titulo: 'Datos y operación',
    queVes: 'Si cada pipeline corrió, cuándo fue la última ingesta, y cuánto llevamos gastado en AWS contra el tope de 50 USD/mes.',
    comoLeerlo: [
      'Pendiente = todavía no existe o espera algo de Kike (llave, correo). Retrasado = corrió tarde o tiene cola.',
      'Alertas al 50/80/100 % y freno automático al 120 % (solo sobre roles de Eslabón).',
    ],
    deDondeSale: ['mock/operacion.json (SIMULADO). En real: Step Functions, tabla ops y Cost Explorer (etiqueta proyecto=eslabon).'],
  },
  conocimiento: {
    titulo: 'Conocimiento: ¿qué se sabía de X el día T?',
    queVes: 'Documentos y eventos que mencionan lo que buscas, publicados a más tardar el día que elijas.',
    comoLeerlo: [
      'Cada documento tiene dos fechas: cuándo pasó y cuándo se supo. Solo cuenta lo que ya se sabía.',
      'Los que coinciden pero se publicaron después se excluyen: usarlos sería look-ahead.',
      'EVIDENCIA = documento oficial; NO VERIFICADO = prensa o memoria; SIMULADO = inventado para la UI.',
    ],
    deDondeSale: ['mock/conocimiento.json: aristas de investigacion/12 §C.3 + eventos sintéticos. En real: S3 Vectors + kn_* con published_at.'],
  },
  bitacora: {
    titulo: 'Bitácora de Kike',
    queVes: 'Tus observaciones con fecha. Cada una es candidata a hipótesis.',
    comoLeerlo: [
      'Escribe lo que viste con el día y los tickers. Mientras más concreto ("reaccionan un día después"), más fácil volverlo hipótesis refutable.',
      'Exporta el JSON y pásalo a la rueda: pre-registro antes de tocar datos.',
    ],
    deDondeSale: ['localStorage de este navegador (clave eslabon.bitacora.v1).'],
  },
};
