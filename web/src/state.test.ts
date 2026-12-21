import { describe, expect, it } from "vitest";
import type { ImageInfo, Result, Scan, Zone } from "./api";
import { DEFAULT_SHARE, initial, reducer, type State } from "./state";

const scan: Scan = {
  id: "C_6-02",
  panel_id: "C_6",
  name: "C_6.raw",
  width: 16384,
  height: 45000,
  status: "nouveau",
  seen_in_training: false,
  annotated: 0,
};
const info = { width: 45000, height: 16384 } as ImageInfo;
const zone = (rank: number) => ({ rank, view: [0, 0, 1, 1] }) as Zone;
const result = (n: number) => ({ zones: Array.from({ length: n }, (_, k) => zone(k + 1)) }) as Result;

const opened = reducer({ ...initial, scans: [scan] }, { type: "open", scan, info });
const explored = (n = 3): State =>
  reducer(reducer(opened, { type: "gathering", result: result(n) }), { type: "exploring" });

describe("parcours", () => {
  it("ouvre un scan avec les réglages par défaut", () => {
    expect(opened.phase).toBe("ouverture");
    expect(opened.share).toBe(DEFAULT_SHARE);
    expect(opened.selection).toBeNull();
  });

  it("passe de l'analyse au rassemblement puis à l'exploration", () => {
    let state = reducer(opened, { type: "analysing", preparing: true });
    expect(state.phase).toBe("analyse");
    expect(state.progress).toEqual({ done: 0, total: 0, preparing: true });
    state = reducer(state, { type: "progress", done: 40, total: 1300 });
    expect(state.progress).toEqual({ done: 40, total: 1300, preparing: false });
    state = reducer(state, { type: "gathering", result: result(2) });
    expect(state.phase).toBe("rassemblement");
    expect(state.progress).toBeNull();
    expect(state.scan?.status).toBe("analyse");
    expect(state.scans[0].status).toBe("analyse"); // la liste d'accueil le sait aussi
    expect(reducer(state, { type: "exploring" }).phase).toBe("exploration");
  });

  it("un scan déjà analysé va droit au rassemblement", () => {
    expect(reducer(opened, { type: "gathering", result: result(1) }).phase).toBe("rassemblement");
  });

  it("une analyse qui échoue rend la main sur la pièce", () => {
    const failed = reducer(reducer(opened, { type: "analysing" }), { type: "error", message: "coupure" });
    expect(failed.phase).toBe("ouverture");
    expect(failed.error).toBe("coupure");
    expect(failed.progress).toBeNull();
  });

  it("revient à l'accueil en oubliant le scan", () => {
    const home = reducer(explored(), { type: "close" });
    expect(home.phase).toBe("accueil");
    expect(home.scan).toBeNull();
    expect(home.result).toBeNull();
    expect(home.scans).toHaveLength(1);
  });
});

describe("zones", () => {
  it("avance et recule dans l'ordre des rangs, sans sortir de la liste", () => {
    let state = reducer(explored(3), { type: "step", by: 1 });
    expect(state.selection).toBe(1);
    state = reducer(state, { type: "step", by: 1 });
    state = reducer(state, { type: "step", by: 1 });
    expect(reducer(state, { type: "step", by: 1 }).selection).toBe(3);
    expect(reducer(state, { type: "step", by: -1 }).selection).toBe(2);
    expect(reducer(explored(3), { type: "step", by: -1 }).selection).toBe(3); // depuis rien : la dernière
    expect(reducer(explored(0), { type: "step", by: 1 }).selection).toBeNull();
  });

  it("oublie la zone choisie après un réglage : les rangs ne désignent plus les mêmes zones", () => {
    const chosen = reducer(explored(5), { type: "select", rank: 4 });
    const after = reducer(chosen, { type: "result", result: result(6) });
    expect(after.selection).toBeNull();
    expect(after.result?.zones).toHaveLength(6);
  });

  it("masque et remontre les marques", () => {
    const hidden = reducer(explored(), { type: "marks" });
    expect(hidden.marks).toBe(false);
    expect(reducer(hidden, { type: "marks" }).marks).toBe(true);
    expect(reducer(hidden, { type: "marks", visible: false }).marks).toBe(false);
  });
});
