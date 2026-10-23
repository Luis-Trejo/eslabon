// Treemap "squarified" (Bruls, Huizing y van Wijk, 2000): rectángulos lo más cuadrados posible, como el mapa de
// Finviz. Función pura: recibe pesos y un rectángulo, devuelve un rectángulo por elemento (mismo orden de entrada).

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Celda<T> extends Rect {
  dato: T;
}

function peorProporcion(fila: number[], lado: number): number {
  const s = fila.reduce((a, b) => a + b, 0);
  const max = Math.max(...fila);
  const min = Math.min(...fila);
  return Math.max((lado * lado * max) / (s * s), (s * s) / (lado * lado * min));
}

export function squarify<T>(items: { peso: number; dato: T }[], caja: Rect): Celda<T>[] {
  const validos = items.filter((i) => i.peso > 0).sort((a, b) => b.peso - a.peso);
  const total = validos.reduce((s, i) => s + i.peso, 0);
  if (total <= 0 || caja.w <= 0 || caja.h <= 0) return [];
  const escala = (caja.w * caja.h) / total;
  const areas = validos.map((i) => i.peso * escala);
  const out: Celda<T>[] = [];
  let { x, y, w, h } = caja;
  let i = 0;
  while (i < areas.length) {
    const lado = Math.min(w, h);
    const fila = [areas[i]];
    let j = i + 1;
    while (j < areas.length && peorProporcion([...fila, areas[j]], lado) <= peorProporcion(fila, lado)) {
      fila.push(areas[j]);
      j++;
    }
    const sumaFila = fila.reduce((a, b) => a + b, 0);
    if (w >= h) {
      // columna a la izquierda
      const ancho = sumaFila / h;
      let yy = y;
      fila.forEach((a, k) => {
        const alto = a / ancho;
        out.push({ x, y: yy, w: ancho, h: alto, dato: validos[i + k].dato });
        yy += alto;
      });
      x += ancho;
      w -= ancho;
    } else {
      // fila arriba
      const alto = sumaFila / w;
      let xx = x;
      fila.forEach((a, k) => {
        const ancho = a / alto;
        out.push({ x: xx, y, w: ancho, h: alto, dato: validos[i + k].dato });
        xx += ancho;
      });
      y += alto;
      h -= alto;
    }
    i = j;
  }
  return out;
}
