// Repères et calculs purs : carte de réponse, seuil, cadrage, appariement des zones.

import type { Box, Zone } from "./api";

/** Case hors pièce : jamais signalée. */
export const OFF = Math.fround(-1e30); // exactement représentable en simple précision
/** Case pas encore analysée. */
export const TODO = Math.fround(-2e30);

export type Heat = { rows: number; cols: number; cell: number; values: Float32Array };

export function emptyHeat(rows: number, cols: number, cell: number): Heat {
  return { rows, cols, cell, values: new Float32Array(rows * cols).fill(TODO) };
}

/** Remplace les « moins l'infini » du serveur par la valeur « hors pièce ». */
export function normalize(values: Float32Array): Float32Array {
  for (let k = 0; k < values.length; k++) if (!Number.isFinite(values[k])) values[k] = OFF;
  return values;
}

/**
 * Écrit un bloc de cases dans la carte. Là où deux tuiles se recouvrent, la case garde la
 * réponse la plus forte, comme côté serveur. Renvoie le bloc tel qu'il est maintenant dans la carte.
 */
export function writeBlock(
  heat: Heat,
  row: number,
  col: number,
  h: number,
  w: number,
  data: Float32Array,
): Float32Array {
  const merged = new Float32Array(h * w);
  for (let i = 0; i < h; i++) {
    for (let j = 0; j < w; j++) {
      const at = (row + i) * heat.cols + col + j;
      const incoming = Number.isFinite(data[i * w + j]) ? data[i * w + j] : OFF;
      const value = Math.max(heat.values[at], incoming); // TODO < OFF < toute réponse
      heat.values[at] = value;
      merged[i * w + j] = value;
    }
  }
  return merged;
}

/** Valeurs des cases situées sur la pièce et déjà analysées, triées par ordre décroissant. */
export function sortedPart(values: Float32Array): Float32Array {
  let n = 0;
  for (let k = 0; k < values.length; k++) if (values[k] > OFF / 2) n++;
  const part = new Float32Array(n);
  n = 0;
  for (let k = 0; k < values.length; k++) if (values[k] > OFF / 2) part[n++] = values[k];
  return part.sort().reverse();
}

/**
 * Seuil qui signale au plus `share` des cases de la pièce (même règle que le serveur) : une case
 * est signalée si sa réponse dépasse strictement le seuil. `null` si rien n'est signalé.
 */
export function cutFor(ordered: Float32Array, share: number): { cut: number | null; flagged: number } {
  const allowed = Math.min(ordered.length, Math.floor(share * ordered.length + 1e-9));
  if (allowed <= 0) return { cut: null, flagged: 0 };
  if (allowed >= ordered.length) return { cut: -Infinity, flagged: ordered.length };
  const cut = ordered[allowed];
  let lo = 0;
  let hi = allowed; // nombre de valeurs strictement au-dessus du seuil, par dichotomie
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (ordered[mid] > cut) lo = mid + 1;
    else hi = mid;
  }
  return { cut, flagged: lo };
}

/** Réponse la plus forte de chaque colonne de cases : le tracé le long de la pièce (NaN = rien). */
export function columnPeaks(heat: Heat): Float32Array {
  const peaks = new Float32Array(heat.cols).fill(Number.NaN);
  for (let r = 0; r < heat.rows; r++) {
    for (let c = 0; c < heat.cols; c++) {
      const v = heat.values[r * heat.cols + c];
      if (v > OFF / 2 && !(v <= peaks[c])) peaks[c] = v;
    }
  }
  return peaks;
}

export type Frame = { cx: number; cy: number; w: number }; // centre et largeur vue, en pixels d'image

/** Cadrage d'une boîte : elle occupe au plus `fill` de la vue, sans descendre sous `minWidth`. */
export function frameFor(box: Box, aspect: number, fill = 0.38, minWidth = 900): Frame {
  const [x0, y0, x1, y1] = box;
  const w = Math.max((x1 - x0) / fill, ((y1 - y0) / fill) * aspect, minWidth);
  return { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, w };
}

export function easeInOut(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

/**
 * Position de la caméra à l'instant `t` (0 à 1) d'un déplacement : elle recule, glisse, puis
 * plonge. Plus la distance est grande devant ce que l'on voit, plus elle recule.
 */
export function flight(from: Frame, to: Frame, t: number): Frame {
  const e = easeInOut(Math.min(1, Math.max(0, t)));
  const distance = Math.hypot(to.cx - from.cx, to.cy - from.cy);
  const lift = Math.min(1.6, (distance / Math.max(from.w, to.w)) * 0.35);
  const w = Math.exp(Math.log(from.w) + (Math.log(to.w) - Math.log(from.w)) * e);
  return {
    cx: from.cx + (to.cx - from.cx) * e,
    cy: from.cy + (to.cy - from.cy) * e,
    w: w * (1 + lift * Math.sin(Math.PI * e)),
  };
}

/** Durée d'un déplacement, en secondes : plus long quand on va loin. */
export function flightDuration(from: Frame, to: Frame): number {
  const distance = Math.hypot(to.cx - from.cx, to.cy - from.cy);
  const zoom = Math.abs(Math.log(to.w / from.w));
  return Math.min(1.4, 0.9 + (distance / Math.max(from.w, to.w)) * 0.06 + zoom * 0.05);
}

function overlap(a: Box, b: Box): number {
  const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]);
  const h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  return w > 0 && h > 0 ? w * h : 0;
}

/**
 * Pour chaque nouvelle zone, l'ancienne zone qu'elle recouvre le plus (ou -1) : c'est d'elle
 * qu'elle naît à l'écran quand le réglage change.
 */
export function matchZones(previous: Zone[], next: Zone[]): number[] {
  return next.map((zone) => {
    let best = -1;
    let bestArea = 0;
    for (let k = 0; k < previous.length; k++) {
      const area = overlap(zone.view, previous[k].view);
      if (area > bestArea) {
        bestArea = area;
        best = k;
      }
    }
    return best;
  });
}

/** Nombre avec espaces fines entre les milliers, à la française. */
/** Ordre de visite des zones : on part de la plus suspecte, puis toujours la plus proche. */
export function tourOrder(zones: Zone[]): number[] {
  if (zones.length === 0) return [];
  const centre = (z: Zone) => [(z.view[0] + z.view[2]) / 2, (z.view[1] + z.view[3]) / 2];
  const left = new Set(zones.map((_, k) => k));
  const order = [0];
  left.delete(0);
  while (left.size) {
    const [x, y] = centre(zones[order[order.length - 1]]);
    let best = -1;
    let bestD = Infinity;
    for (const k of left) {
      const [cx, cy] = centre(zones[k]);
      const d = (cx - x) ** 2 + (cy - y) ** 2;
      if (d < bestD) {
        bestD = d;
        best = k;
      }
    }
    order.push(best);
    left.delete(best);
  }
  return order.map((k) => zones[k].rank);
}

/** Nombre de formes de l'annotateur qu'au moins une zone recoupe. */
export function matchedShapes(shapes: { view: Box }[], zones: Zone[]): number {
  return shapes.filter((s) =>
    zones.some((z) => z.view[0] <= s.view[2] && z.view[2] >= s.view[0] && z.view[1] <= s.view[3] && z.view[3] >= s.view[1]),
  ).length;
}

export function thousands(n: number): string {
  return Math.round(n)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f");
}

/** Part en pourcentage, à la française. */
export function percent(share: number, digits = 2): string {
  return `${(100 * share).toFixed(digits).replace(".", ",")}\u00a0%`;
}
