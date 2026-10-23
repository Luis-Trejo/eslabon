// Escalas de color y agrupaciones visuales compartidas por las vistas.

const mezcla = (a: [number, number, number], b: [number, number, number], t: number) =>
  `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * t)).join(',')})`;

const NEUTRO: [number, number, number] = [42, 50, 68];
const ROJO: [number, number, number] = [220, 70, 66];
const VERDE: [number, number, number] = [38, 178, 108];
const AZUL: [number, number, number] = [46, 130, 220];

/**
 * Divergente para variación del día (estilo Finviz): rojo ← gris → verde, saturando en ±tope %.
 * Dos tonos y un gris neutro en medio (nunca un tono en el punto medio).
 */
export function colorVariacion(v: number | null | undefined, tope = 3): string {
  if (v == null || !Number.isFinite(v)) return 'rgb(30,36,50)';
  const t = Math.min(1, Math.abs(v) / tope);
  return mezcla(NEUTRO, v >= 0 ? VERDE : ROJO, t);
}

/** Divergente para correlación: rojo (−1) ← gris (0) → azul (+1). */
export function colorCorrelacion(r: number | null | undefined): string {
  if (r == null || !Number.isFinite(r)) return 'rgb(30,36,50)';
  return mezcla(NEUTRO, r >= 0 ? AZUL : ROJO, Math.min(1, Math.abs(r)));
}

/** Grupos de color del grafo: máximo 6 + "otros" en gris (paleta categórica validada, orden fijo). */
export const GRUPOS = [
  { id: 'energia', txt: 'Energía y red (L09-L13)', color: '#c98500', capas: ['L09_energia', 'L10_red_electrica', 'L11_enfriamiento', 'L12_agua', 'L13_reits'] },
  { id: 'chips', txt: 'Chips: diseño, memoria, foundry, equipo (L02-L06)', color: '#d95926', capas: ['L02_diseno', 'L03_memoria', 'L04_foundry', 'L05_equipo', 'L06_materiales'] },
  { id: 'redes', txt: 'Redes y servidores (L07-L08)', color: '#199e70', capas: ['L07_redes', 'L08_servidores'] },
  { id: 'nube', txt: 'Nube e hiperescaladores (L01, L14)', color: '#3987e5', capas: ['L01_nube', 'L14_software', 'L14_perdedores'] },
  { id: 'privadas', txt: 'Laboratorios y clientes finales', color: '#9085e9', capas: ['PRIVADA', 'ANONIMO'] },
  { id: 'otros', txt: 'Otros / no cotiza', color: '#5b6a85', capas: [] as string[] },
] as const;

export type IdGrupo = (typeof GRUPOS)[number]['id'];

/**
 * Columna (grupo) de los nodos que no cotizan, según su papel en investigacion/12 §C.3. Ordenadas de proveedor a
 * comprador: la flecha (quien vende → quien compra) corre casi siempre de izquierda a derecha.
 */
const COLUMNA_NO_COTIZA: Record<string, IdGrupo> = {
  TerraPower: 'energia', Kairos: 'energia', TVA: 'energia', 'Energy Northwest': 'energia', BEP: 'energia', Kiewit: 'energia',
  Elementl: 'energia', 'Intersect Power': 'energia', 'X-energy': 'energia', Calpine: 'energia', 'LS Power': 'energia',
  'Clientes de gas': 'privadas', Brookfield: 'privadas', Fluidstack: 'nube', 'Proveedor X de SMCI': 'chips',
  'Clientes A/B de NVDA': 'privadas', '2 clientes de CRDO': 'privadas', '3 clientes de CLS': 'privadas',
};

export function grupoDe(capa: string, id?: string) {
  if (id && COLUMNA_NO_COTIZA[id]) return GRUPOS.find((g) => g.id === COLUMNA_NO_COTIZA[id])!;
  return GRUPOS.find((g) => (g.capas as readonly string[]).includes(capa)) ?? GRUPOS[GRUPOS.length - 1];
}
