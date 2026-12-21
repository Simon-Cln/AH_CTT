// État de l'application. Les grosses données (carte de réponse) vivent hors de l'état ; ici,
// seulement ce qui décide de ce que l'écran affiche.

import type { ImageInfo, Result, Scan } from "./api";

export type Phase = "accueil" | "ouverture" | "analyse" | "rassemblement" | "exploration";

export type Progress = { done: number; total: number; preparing: boolean };

export type State = {
  scans: Scan[];
  modelReady: boolean;
  phase: Phase;
  scan: Scan | null;
  info: ImageInfo | null;
  progress: Progress | null;
  result: Result | null;
  selection: number | null; // rang de la zone choisie
  share: number;
  marks: boolean;
  error: string | null;
};

export const DEFAULT_SHARE = 0.01;

export const initial: State = {
  scans: [],
  modelReady: true,
  phase: "accueil",
  scan: null,
  info: null,
  progress: null,
  result: null,
  selection: null,
  share: DEFAULT_SHARE,
  marks: true,
  error: null,
};

export type Action =
  | { type: "scans"; scans: Scan[]; modelReady: boolean }
  | { type: "open"; scan: Scan; info: ImageInfo }
  | { type: "close" }
  | { type: "analysing"; preparing?: boolean }
  | { type: "progress"; done: number; total: number }
  | { type: "gathering"; result: Result }
  | { type: "exploring" }
  | { type: "result"; result: Result }
  | { type: "share"; share: number }
  | { type: "select"; rank: number | null }
  | { type: "step"; by: 1 | -1 }
  | { type: "marks"; visible?: boolean }
  | { type: "error"; message: string | null };

export function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "scans":
      return { ...state, scans: action.scans, modelReady: action.modelReady };
    case "open":
      return {
        ...state,
        phase: "ouverture",
        scan: action.scan,
        info: action.info,
        progress: null,
        result: null,
        selection: null,
        share: DEFAULT_SHARE,
        marks: true,
        error: null,
      };
    case "close":
      return { ...state, phase: "accueil", scan: null, info: null, progress: null, result: null, selection: null, error: null };
    case "analysing":
      return {
        ...state,
        phase: "analyse",
        error: null,
        progress: { done: state.progress?.done ?? 0, total: state.progress?.total ?? 0, preparing: action.preparing ?? false },
      };
    case "progress":
      return { ...state, progress: { done: action.done, total: action.total, preparing: false } };
    case "gathering":
      return {
        ...state,
        phase: "rassemblement",
        result: action.result,
        progress: null,
        scan: state.scan ? { ...state.scan, status: "analyse" } : null,
        scans: state.scans.map((s) => (s.id === state.scan?.id ? { ...s, status: "analyse" } : s)),
      };
    case "exploring":
      return state.phase === "rassemblement" ? { ...state, phase: "exploration" } : state;
    case "result":
      // Après un changement de réglage, les rangs ne désignent plus les mêmes zones : on ne
      // garde pas de zone choisie. La vue, elle, ne bouge pas.
      return { ...state, result: action.result, selection: null };
    case "share":
      return { ...state, share: action.share };
    case "select":
      return { ...state, selection: action.rank };
    case "step": {
      const zones = state.result?.zones ?? [];
      if (zones.length === 0) return state;
      const current = state.selection ?? (action.by === 1 ? 0 : zones.length + 1);
      const rank = Math.min(zones.length, Math.max(1, current + action.by));
      return { ...state, selection: rank };
    }
    case "marks":
      return { ...state, marks: action.visible ?? !state.marks };
    case "error":
      // Une analyse qui échoue rend la main : on revient à la pièce, prête à être relancée.
      return {
        ...state,
        error: action.message,
        progress: action.message ? null : state.progress,
        phase: action.message && state.phase === "analyse" ? "ouverture" : state.phase,
      };
  }
}
