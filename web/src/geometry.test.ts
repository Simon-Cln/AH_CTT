import { describe, expect, it } from "vitest";
import type { Zone } from "./api";
import {
  OFF,
  TODO,
  columnPeaks,
  cutFor,
  emptyHeat,
  flight,
  flightDuration,
  frameFor,
  matchZones,
  matchedShapes,
  normalize,
  percent,
  sortedPart,
  thousands,
  tourOrder,
  writeBlock,
} from "./geometry";

const zone = (rank: number, view: [number, number, number, number]): Zone => ({
  rank,
  x0: 0,
  y0: 0,
  x1: 0,
  y1: 0,
  area_px: 0,
  n_cells: 1,
  score: 1,
  mean_score: 1,
  view,
});

describe("carte de réponse", () => {
  it("commence entièrement « à analyser »", () => {
    const heat = emptyHeat(2, 3, 32);
    expect(Array.from(heat.values)).toEqual(Array(6).fill(TODO));
  });

  it("garde la réponse la plus forte là où deux tuiles se recouvrent", () => {
    const heat = emptyHeat(2, 3, 32);
    writeBlock(heat, 0, 0, 2, 2, new Float32Array([1, 5, -Infinity, 2]));
    const merged = writeBlock(heat, 0, 1, 2, 2, new Float32Array([3, 7, 4, -Infinity]));
    expect(Array.from(heat.values)).toEqual([1, 5, 7, OFF, 4, OFF]);
    expect(Array.from(merged)).toEqual([5, 7, 4, OFF]); // le bloc tel qu'il est dans la carte
  });

  it("remplace l'infini négatif par « hors pièce »", () => {
    expect(Array.from(normalize(new Float32Array([1, -Infinity, 2])))).toEqual([1, OFF, 2]);
  });
});

describe("seuil par part de surface", () => {
  const ordered = sortedPart(new Float32Array([5, 4, 4, 1, OFF, TODO]));

  it("ne trie que les cases de la pièce déjà analysées", () => {
    expect(Array.from(ordered)).toEqual([5, 4, 4, 1]);
  });

  it("applique la règle du serveur, ex æquo compris", () => {
    expect(cutFor(ordered, 0.25)).toEqual({ cut: 4, flagged: 1 });
    expect(cutFor(ordered, 0.5)).toEqual({ cut: 4, flagged: 1 }); // les ex æquo ne passent pas
    expect(cutFor(ordered, 0.75)).toEqual({ cut: 1, flagged: 3 });
    expect(cutFor(ordered, 1)).toEqual({ cut: -Infinity, flagged: 4 });
    expect(cutFor(ordered, 0.1)).toEqual({ cut: null, flagged: 0 });
    expect(cutFor(new Float32Array(), 0.5)).toEqual({ cut: null, flagged: 0 });
  });

  it("signale toujours plus quand la part augmente", () => {
    const values = sortedPart(Float32Array.from({ length: 500 }, (_, k) => Math.sin(k) * 3));
    let last = 0;
    for (const share of [0.001, 0.01, 0.05, 0.2, 0.9]) {
      const { flagged } = cutFor(values, share);
      expect(flagged).toBeGreaterThanOrEqual(last);
      expect(flagged).toBeLessThanOrEqual(Math.floor(share * values.length + 1e-9));
      last = flagged;
    }
  });
});

describe("caméra", () => {
  const from = { cx: 1000, cy: 500, w: 4000 };
  const to = { cx: 30000, cy: 9000, w: 1200 };

  it("part du cadrage de départ et arrive exactement au cadrage voulu", () => {
    const start = flight(from, to, 0);
    expect(start.cx).toBe(from.cx);
    expect(start.cy).toBe(from.cy);
    expect(start.w).toBeCloseTo(from.w);
    const end = flight(from, to, 1);
    expect(end.cx).toBeCloseTo(to.cx);
    expect(end.cy).toBeCloseTo(to.cy);
    expect(end.w).toBeCloseTo(to.w);
  });

  it("recule en chemin quand la cible est loin", () => {
    expect(flight(from, to, 0.5).w).toBeGreaterThan(Math.max(from.w, to.w));
    const near = { cx: 1100, cy: 520, w: 3800 };
    expect(flight(from, near, 0.5).w).toBeLessThan(from.w * 1.05); // presque pas pour un voisin
  });

  it("avance sans jamais revenir en arrière", () => {
    let last = from.cx;
    for (let t = 0; t <= 1; t += 0.05) {
      const { cx } = flight(from, to, t);
      expect(cx).toBeGreaterThanOrEqual(last - 1e-6);
      last = cx;
    }
  });

  it("dure entre 0,9 et 1,4 seconde selon la distance", () => {
    expect(flightDuration(from, { ...from })).toBeCloseTo(0.9);
    expect(flightDuration(from, to)).toBeGreaterThan(1);
    expect(flightDuration(from, { cx: 9e6, cy: 0, w: 10 })).toBe(1.4);
  });

  it("cadre une zone en lui laissant de l'air, sans zoomer à l'excès", () => {
    const frame = frameFor([1000, 2000, 1400, 2200], 2);
    expect(frame.cx).toBe(1200);
    expect(frame.cy).toBe(2100);
    expect(frame.w).toBeCloseTo(Math.max(400 / 0.38, (200 / 0.38) * 2));
    expect(frameFor([10, 10, 20, 20], 2).w).toBe(900); // jamais plus près que 900 px de large
  });
});

describe("zones", () => {
  it("rattache chaque nouvelle zone à l'ancienne qu'elle recouvre le plus", () => {
    const before = [zone(1, [0, 0, 10, 10]), zone(2, [100, 100, 120, 120])];
    const after = [zone(1, [0, 0, 30, 30]), zone(2, [95, 95, 125, 125]), zone(3, [500, 500, 510, 510])];
    expect(matchZones(before, after)).toEqual([0, 1, -1]);
    expect(matchZones([], after)).toEqual([-1, -1, -1]);
  });
});

describe("nombres", () => {
  it("s'écrivent à la française", () => {
    expect(thousands(13184)).toBe("13\u202f184");
    expect(thousands(980)).toBe("980");
    expect(percent(0.0123)).toBe("1,23\u00a0%");
    expect(percent(0.05, 0)).toBe("5\u00a0%");
  });
});

describe("tracé le long de la pièce", () => {
  it("garde la réponse la plus forte de chaque colonne et ignore ce qui n'est pas la pièce", () => {
    const heat = emptyHeat(2, 3, 32);
    heat.values.set([1, OFF, TODO, 4, OFF, TODO]);
    const peaks = columnPeaks(heat);
    expect(peaks[0]).toBe(4);
    expect(Number.isNaN(peaks[1])).toBe(true);
    expect(Number.isNaN(peaks[2])).toBe(true);
  });
});

describe("ronde et comparaison", () => {
  it("visite la zone la plus proche à chaque pas, en partant de la plus suspecte", () => {
    const zones = [zone(1, [0, 0, 10, 10]), zone(2, [900, 0, 910, 10]), zone(3, [100, 0, 110, 10]), zone(4, [500, 0, 510, 10])];
    expect(tourOrder(zones)).toEqual([1, 3, 4, 2]);
    expect(tourOrder([])).toEqual([]);
  });

  it("compte les annotations qu'une zone recoupe", () => {
    const zones = [zone(1, [0, 0, 100, 100])];
    const shapes = [{ view: [90, 90, 120, 120] as [number, number, number, number] }, { view: [200, 0, 220, 10] as [number, number, number, number] }];
    expect(matchedShapes(shapes, zones)).toBe(1);
  });
});
