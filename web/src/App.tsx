// Orchestration : ouvrir un scan, suivre son analyse en direct, rassembler les réactions en
// zones, puis explorer. Aucun écran ne remplace le précédent : chaque état se transforme.

import gsap from "gsap";
import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import {
  type AnalysisEvent,
  ApiError,
  type Scan,
  type Shape,
  decodeValues,
  fetchAnnotations,
  fetchHeat,
  fetchZones,
  imageInfo,
  listScans,
  openEvents,
  overviewUrl,
  startAnalysis,
} from "./api";
import {
  type Heat,
  OFF,
  TODO,
  columnPeaks,
  cutFor,
  emptyHeat,
  frameFor,
  matchedShapes,
  normalize,
  sortedPart,
  thousands,
  tourOrder,
  writeBlock,
} from "./geometry";
import { ARRIVE, QUICK, STATE, TRAVEL, seconds } from "./motion";
import { Controls } from "./panels/Controls";
import { Dock, type ToolSpec } from "./panels/Dock";
import { Help } from "./panels/Help";
import { Ruler, type RulerHandle } from "./panels/Ruler";
import { ScanSheet } from "./panels/ScanSheet";
import { Side } from "./panels/Side";
import { initial, reducer } from "./state";
import { Crackle } from "./sound";
import { type Margins, Viewer, type ViewerHandle } from "./viewer/Viewer";
import type { Compare } from "./viewer/zoneLayer";

const MARGINS: Margins = { left: 356, right: 316, top: 84, bottom: 140 };
const VEIL = 0.3; // le révélateur : un voile blanc léger, la surface reste lisible dessous
const PAUSE = 3400; // ronde d'inspection : temps passé sur chaque zone, en millisecondes

type Lift = { src: string; from: DOMRect }; // la vignette cliquée, en route vers la pièce

function message(failure: unknown): string {
  return failure instanceof ApiError ? failure.message : "Une erreur inattendue s'est produite.";
}

export function App() {
  const [state, dispatch] = useReducer(reducer, initial);
  const [lift, setLift] = useState<Lift | null>(null);
  const [provisional, setProvisional] = useState(0);
  const [flaggedNow, setFlaggedNow] = useState(0);
  const [developer, setDeveloper] = useState(true);
  const [lamp, setLamp] = useState(false);
  const [touring, setTouring] = useState(false);
  const [shapes, setShapes] = useState<Shape[]>([]);
  const [compare, setCompare] = useState<Compare>("off");
  const [split, setSplit] = useState(() => Math.round(window.innerWidth / 2));
  const [gauging, setGauging] = useState(false);
  const [sound, setSound] = useState(false);
  const [help, setHelp] = useState(false);
  const crackle = useRef(new Crackle());
  const helpOpen = useRef(false);
  helpOpen.current = help;
  const veil = useRef(VEIL);
  veil.current = developer ? VEIL : 0;

  const viewer = useRef<ViewerHandle | null>(null);
  const ruler = useRef<RulerHandle>(null);
  const lifted = useRef<HTMLImageElement>(null);
  const heat = useRef<Heat | null>(null);
  const ordered = useRef<Float32Array>(new Float32Array());
  const closeEvents = useRef<(() => void) | null>(null);
  const pending = useRef<AbortController | null>(null);
  const current = useRef(state);
  current.current = state;

  // --- Scans disponibles ------------------------------------------------------------

  useEffect(() => {
    listScans()
      .then(({ scans, model }) => dispatch({ type: "scans", scans, modelReady: model !== null }))
      .catch((failure) => dispatch({ type: "error", message: message(failure) }));
  }, []);

  const open = useCallback(async (scan: Scan, image: HTMLImageElement) => {
    try {
      const info = await imageInfo(scan.id);
      setLift({ src: overviewUrl(scan.id), from: image.getBoundingClientRect() });
      dispatch({ type: "open", scan, info });
    } catch (failure) {
      dispatch({ type: "error", message: message(failure) });
    }
  }, []);

  const close = useCallback(() => {
    closeEvents.current?.();
    pending.current?.abort();
    heat.current = null;
    ordered.current = new Float32Array();
    setLift(null);
    setLamp(false);
    setTouring(false);
    setGauging(false);
    setCompare("off");
    setShapes([]);
    dispatch({ type: "close" });
    listScans()
      .then(({ scans, model }) => dispatch({ type: "scans", scans, modelReady: model !== null }))
      .catch(() => undefined);
  }, []);

  // --- Couche des réactions ---------------------------------------------------------

  const applyCut = useCallback((share: number) => {
    const v = viewer.current;
    if (!v) return 0;
    const { cut, flagged } = cutFor(ordered.current, share);
    v.uniforms.cut = cut;
    v.uniforms.top = ordered.current.length ? ordered.current[0] : 1;
    v.uniforms.floor = ordered.current.length ? ordered.current[ordered.current.length - 1] : 0;
    v.invalidate();
    if (heat.current) ruler.current?.setTrace(columnPeaks(heat.current), cut);
    return flagged;
  }, []);

  /** Les réactions se rassemblent en zones : les cadres se tracent dans l'ordre des rangs. */
  const gather = useCallback(async (scanId: string) => {
    const result = await fetchZones(scanId, current.current.share);
    const v = viewer.current;
    if (!v || current.current.scan?.id !== scanId) return;
    setFlaggedNow(applyCut(current.current.share));
    v.zones.setZones(result.zones, "gather");
    dispatch({ type: "gathering", result });
    const settle = seconds(Math.min(result.zones.length * 0.022, 1.3) + 0.9);
    gsap.delayedCall(settle, () => dispatch({ type: "exploring" }));
  }, [applyCut]);

  /** Un scan déjà analysé : sa carte revient d'un trait, sans calcul. */
  const reopen = useCallback(async (scanId: string) => {
    const loaded = await fetchHeat(scanId);
    const v = viewer.current;
    if (!v || current.current.scan?.id !== scanId) return;
    heat.current = { ...loaded, values: normalize(loaded.values) };
    ordered.current = sortedPart(heat.current.values);
    v.heat.setHeat(heat.current);
    Object.assign(v.uniforms, { veil: veil.current, reveal: 1, sweep: 0, marks: 1 });
    applyCut(current.current.share);
    const pass = { at: 0 };
    gsap.to(pass, {
      at: 1.25, // le trait sort de la pièce : les dernières taches finissent de ressortir
      duration: seconds(1.6),
      ease: TRAVEL,
      onUpdate: () => {
        v.uniforms.sweep = pass.at;
        ruler.current?.setSweep(pass.at > 1 ? -1 : pass.at);
        v.invalidate();
      },
      onComplete: () => {
        Object.assign(v.uniforms, { reveal: 1, sweep: -1 });
        ruler.current?.setSweep(-1);
        v.invalidate();
      },
    });
    await gather(scanId);
  }, [applyCut, gather]);

  // --- Analyse en direct ------------------------------------------------------------

  const follow = useCallback((scanId: string) => {
    const sweep = { at: 0 };
    let batches = 0;
    const onEvent = (event: AnalysisEvent) => {
      const v = viewer.current;
      if (!v || current.current.scan?.id !== scanId) return;
      if (event.type === "prepare") {
        dispatch({ type: "analysing", preparing: true });
      } else if (event.type === "start") {
        heat.current = emptyHeat(event.rows, event.cols, event.cell);
        v.heat.setHeat(heat.current);
        Object.assign(v.uniforms, { cut: null, reveal: 1, sweep: 0, marks: 1, veil: veil.current });
        dispatch({ type: "progress", done: 0, total: event.total });
      } else if (event.type === "batch" && heat.current) {
        const values = decodeValues(event.data);
        const cut = v.uniforms.cut;
        if (cut !== null) crackle.current.tick(values.reduce((n, x) => n + (x > cut ? 1 : 0), 0));
        let offset = 0;
        for (const [row, col, h, w] of event.tiles) {
          const merged = writeBlock(heat.current, row, col, h, w, values.subarray(offset, offset + h * w));
          v.heat.writeBlock(row, col, h, w, merged);
          offset += h * w;
        }
        // Les tuiles sont parcourues bande après bande le long de la pièce : l'avancement donne
        // directement la position du trait.
        const reached = event.total ? event.done / event.total : 0;
        if (++batches % 4 === 0) {
          // seuil provisoire : la part demandée, parmi ce qui est déjà analysé
          ordered.current = sortedPart(heat.current.values);
          setProvisional(applyCut(current.current.share));
        }
        gsap.to(sweep, {
          at: Math.max(sweep.at, reached),
          duration: seconds(0.6),
          ease: "none",
          overwrite: true,
          onUpdate: () => {
            v.uniforms.sweep = sweep.at;
            ruler.current?.setSweep(sweep.at);
            v.invalidate();
          },
        });
        v.invalidate();
        dispatch({ type: "progress", done: event.done, total: event.total });
      } else if (event.type === "done" && heat.current) {
        // Certaines cases en bord de pièce ne sont couvertes par aucune tuile : elles sont hors pièce.
        for (let k = 0; k < heat.current.values.length; k++) {
          if (heat.current.values[k] < (TODO + OFF) / 2) heat.current.values[k] = OFF;
        }
        v.heat.setHeat(heat.current);
        ordered.current = sortedPart(heat.current.values);
        gsap.killTweensOf(sweep);
        gsap.to(sweep, {
          at: 1.25,
          duration: seconds(1.2),
          ease: ARRIVE,
          onUpdate: () => {
            v.uniforms.sweep = sweep.at;
            ruler.current?.setSweep(sweep.at > 1 ? -1 : sweep.at);
            v.invalidate();
          },
          onComplete: () => {
            Object.assign(v.uniforms, { sweep: -1 });
            ruler.current?.setSweep(-1);
            v.invalidate();
          },
        });
        gather(scanId).catch((failure) => dispatch({ type: "error", message: message(failure) }));
      } else if (event.type === "error") {
        dispatch({ type: "error", message: `L'analyse s'est interrompue. ${event.message} Vous pouvez la relancer.` });
      }
    };
    closeEvents.current?.();
    closeEvents.current = openEvents(scanId, onEvent);
  }, [applyCut, gather]);

  const analyse = useCallback(async () => {
    const scan = current.current.scan;
    if (!scan) return;
    dispatch({ type: "analysing", preparing: true });
    setProvisional(0);
    try {
      const status = await startAnalysis(scan.id);
      if (status === "analyse") await reopen(scan.id);
      else follow(scan.id);
    } catch (failure) {
      dispatch({ type: "error", message: message(failure) });
    }
  }, [follow, reopen]);

  // --- La vignette devient la pièce -------------------------------------------------

  const ready = useCallback(() => {
    const scan = current.current.scan;
    const v = viewer.current;
    if (!scan || !v) return;
    const image = lifted.current;
    if (image) {
      const to = v.restingRect();
      gsap.to(image, {
        left: to.left,
        top: to.top,
        width: to.width,
        height: to.height,
        duration: seconds(0.7),
        ease: TRAVEL,
        onComplete: () => {
          gsap.to(image, { opacity: 0, duration: seconds(QUICK), onComplete: () => setLift(null) });
        },
      });
    }
    fetchAnnotations(scan.id)
      .then((list) => {
        if (current.current.scan?.id !== scan.id) return;
        setShapes(list);
        viewer.current?.shapes(list);
      })
      .catch(() => undefined); // sans annotations, la comparaison reste simplement vide
    if (scan.status === "analyse") {
      reopen(scan.id).catch((failure) => dispatch({ type: "error", message: message(failure) }));
    } else if (scan.status === "en_cours") {
      dispatch({ type: "analysing" });
      follow(scan.id);
    }
  }, [follow, reopen]);

  // --- Réglage : la couche suit le geste, les zones suivent le serveur ---------------

  const setShare = useCallback((share: number) => {
    dispatch({ type: "share", share });
    setFlaggedNow(applyCut(share));
    const scanId = current.current.scan?.id;
    if (!scanId) return;
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    window.setTimeout(() => {
      if (controller.signal.aborted) return;
      fetchZones(scanId, share, controller.signal)
        .then((result) => {
          if (controller.signal.aborted) return;
          viewer.current?.zones.setZones(result.zones, "update");
          dispatch({ type: "result", result });
        })
        .catch((failure) => {
          if ((failure as Error).name !== "AbortError") dispatch({ type: "error", message: message(failure) });
        });
    }, 40);
  }, [applyCut]);

  // --- Zone choisie : la caméra s'y rend ---------------------------------------------

  useEffect(() => {
    const v = viewer.current;
    const info = state.info;
    if (!v || !info) return;
    v.zones.select(state.selection);
    const zone = state.result?.zones.find((z) => z.rank === state.selection);
    if (zone) {
      const width = window.innerWidth - MARGINS.left - MARGINS.right;
      const height = window.innerHeight - MARGINS.top - MARGINS.bottom;
      v.fly(frameFor(zone.view, width / height));
    }
    // seule la zone choisie déclenche un déplacement, pas chaque nouveau résultat
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.selection]);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    gsap.to(v.uniforms, { marks: state.marks ? 1 : 0, duration: seconds(QUICK), onUpdate: v.invalidate });
  }, [state.marks]);

  const overview = useCallback(() => {
    setTouring(false);
    dispatch({ type: "select", rank: null });
    viewer.current?.home();
  }, []);

  // --- Outils du contrôleur : révélateur, lampe rasante, ronde d'inspection ----------

  useEffect(() => {
    const v = viewer.current;
    if (!v || !v.heat.ready) return;
    gsap.to(v.uniforms, { veil: developer ? VEIL : 0, duration: seconds(STATE), ease: ARRIVE, onUpdate: v.invalidate });
  }, [developer]);

  useEffect(() => {
    viewer.current?.lamp(lamp);
  }, [lamp]);

  // La ronde part de la zone la plus suspecte et va toujours à la plus proche : son chemin
  // est tracé sur la pièce.
  useEffect(() => {
    const zones = current.current.result?.zones ?? [];
    if (!touring || zones.length === 0) {
      viewer.current?.path(null);
      return;
    }
    const order = tourOrder(zones);
    const byRank = new Map(zones.map((z) => [z.rank, z]));
    viewer.current?.path(
      order.map((rank) => {
        const z = byRank.get(rank)!;
        return [(z.view[0] + z.view[2]) / 2, (z.view[1] + z.view[3]) / 2];
      }),
    );
    let step = 0;
    dispatch({ type: "select", rank: order[0] });
    const timer = window.setInterval(() => {
      step += 1;
      if (step >= order.length) setTouring(false);
      else dispatch({ type: "select", rank: order[step] });
    }, PAUSE);
    return () => window.clearInterval(timer);
  }, [touring]);

  // Comparaison avec l'annotateur, pied à coulisse, son.
  useEffect(() => {
    viewer.current?.compare(compare, split);
  }, [compare, split]);

  useEffect(() => {
    viewer.current?.gauge(gauging);
  }, [gauging]);

  useEffect(() => {
    if (sound) crackle.current.start();
    else crackle.current.stop();
  }, [sound]);

  /** Relecture : tirer sur la règle ramène le trait ; au relâcher, le balayage repart de là. */
  const scrub = useCallback((position: number | null) => {
    const v = viewer.current;
    if (!v || !v.heat.ready || current.current.phase !== "exploration") return;
    gsap.killTweensOf(v.uniforms, "sweep");
    if (position !== null) {
      v.uniforms.sweep = position;
      ruler.current?.setSweep(position);
      v.invalidate();
      return;
    }
    gsap.to(v.uniforms, {
      sweep: 1.25,
      duration: seconds(1.4),
      ease: TRAVEL,
      onUpdate: () => {
        ruler.current?.setSweep(v.uniforms.sweep > 1 ? -1 : v.uniforms.sweep);
        v.invalidate();
      },
      onComplete: () => {
        v.uniforms.sweep = -1;
        v.invalidate();
      },
    });
  }, []);

  const point = useCallback((p: { x: number; y: number } | null) => {
    const info = current.current.info;
    if (!p || !info) {
      ruler.current?.setPoint("");
      return;
    }
    // Les pièces sont couchées : on redonne la position dans le scan d'origine.
    const x = info.rotated ? info.scan_width - p.y : p.x;
    const y = info.rotated ? p.x : p.y;
    ruler.current?.setPoint(`x ${thousands(Math.round(x))} · y ${thousands(Math.round(y))}`);
  }, []);

  const nextCompare = useCallback(
    () => setCompare((mode) => (mode === "off" ? "overlay" : mode === "overlay" ? "curtain" : "off")),
    [],
  );

  // --- Clavier ----------------------------------------------------------------------

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey) return;
      const exploring = current.current.phase === "exploration" || current.current.phase === "rassemblement";
      if (!exploring) return;
      // Sur le curseur de réglage, les flèches gardent leur rôle habituel.
      const onSlider = (event.target as HTMLElement).tagName === "INPUT";
      if (!onSlider && (event.key === "ArrowDown" || event.key === "j")) dispatch({ type: "step", by: 1 });
      else if (!onSlider && (event.key === "ArrowUp" || event.key === "k")) dispatch({ type: "step", by: -1 });
      else if (event.key === "Escape" && helpOpen.current) setHelp(false);
      else if (event.key === "Escape" || event.key === "0") overview();
      else if (event.key === "h" || event.key === "H") dispatch({ type: "marks" });
      else if (event.key === "r" || event.key === "R") setDeveloper((on) => !on);
      else if (event.key === "l" || event.key === "L") setLamp((on) => !on);
      else if (event.key === "a" || event.key === "A") nextCompare();
      else if (event.key === "m" || event.key === "M") setGauging((on) => !on);
      else if (event.key === "s" || event.key === "S") setSound((on) => !on);
      else if (event.key === "?") setHelp((on) => !on);
      else if (event.key === " " && (event.target as HTMLElement).tagName !== "BUTTON") setTouring((on) => !on);
      else return;
      event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [overview, nextCompare]);

  const tools: ToolSpec[] = [
    { id: "marks", label: "Taches et cercles", keyName: "H", on: state.marks, onToggle: () => dispatch({ type: "marks" }) },
    { id: "developer", label: "Révélateur", keyName: "R", on: developer, onToggle: () => setDeveloper((on) => !on) },
    {
      id: "compare",
      label: "Annotations",
      keyName: "A",
      on: compare !== "off",
      detail: compare === "overlay" ? "superposées" : compare === "curtain" ? "en rideau" : undefined,
      onToggle: nextCompare,
    },
    { id: "lamp", label: "Lampe rasante", keyName: "L", on: lamp, onToggle: () => setLamp((on) => !on) },
    { id: "gauge", label: "Pied à coulisse", keyName: "M", on: gauging, onToggle: () => setGauging((on) => !on) },
    { id: "tour", label: "Ronde d'inspection", keyName: "Espace", on: touring, onToggle: () => setTouring((on) => !on) },
    { id: "sound", label: "Crépitement", keyName: "S", on: sound, onToggle: () => setSound((on) => !on) },
    { id: "help", label: "Aide", keyName: "?", on: help, onToggle: () => setHelp((on) => !on) },
  ];
  const matched =
    shapes.length && state.result ? { found: matchedShapes(shapes, state.result.zones), total: shapes.length } : null;

  // --- Rendu ------------------------------------------------------------------------

  const { scan, info, phase } = state;
  return (
    <>
      {phase === "accueil" || !scan || !info ? (
        <>
          <ScanSheet scans={state.scans} modelReady={state.modelReady} onOpen={open} />
          {state.error && (
            <p className="avis avis--flottant" role="alert">
              {state.error}
            </p>
          )}
        </>
      ) : (
        <div className="atelier">
          <Viewer
            key={scan.id}
            handle={viewer}
            scanId={scan.id}
            info={info}
            margins={MARGINS}
            onView={(view) => ruler.current?.setView(view.x0, view.x1)}
            onPoint={point}
            onReady={ready}
            onFailure={(text) => dispatch({ type: "error", message: text })}
          />
          <Side
            state={state}
            provisional={provisional}
            onBack={close}
            onAnalyse={analyse}
            onSelect={(rank) => dispatch({ type: "select", rank })}
            onHover={(rank) => viewer.current?.zones.pulse(rank)}
          />
          <Controls
            state={state}
            flaggedNow={flaggedNow}
            matched={matched}
            onShare={setShare}
            onStep={(by) => dispatch({ type: "step", by })}
            onOverview={overview}
          />
          {(phase === "rassemblement" || phase === "exploration") && <Dock tools={tools} />}
          {help && <Help reading={state.result?.reading ?? []} onClose={() => setHelp(false)} />}
          {compare === "curtain" && (
            <div
              className="rideau"
              style={{ left: split }}
              role="separator"
              aria-label="Rideau : annotateur à gauche, détecteur à droite"
              onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
              onPointerMove={(event) => {
                if (event.buttons !== 1) return;
                setSplit(Math.max(MARGINS.left, Math.min(window.innerWidth - MARGINS.right, event.clientX)));
              }}
            >
              <span className="rideau__nom rideau__nom--gauche">Annotateur</span>
              <span className="rideau__nom">Détecteur</span>
              <span className="rideau__prise" aria-hidden="true" />
            </div>
          )}
          <Ruler
            ref={ruler}
            info={info}
            zones={state.result?.zones ?? []}
            selection={state.selection}
            onSelect={(rank) => dispatch({ type: "select", rank })}
            onScrub={scrub}
            onJump={(x) => {
              const whole = viewer.current?.whole();
              if (whole) viewer.current?.fly({ cx: x, cy: info.height / 2, w: Math.min(whole.w, info.height * 2.2) });
            }}
          />
        </div>
      )}
      {lift && (
        <img
          ref={lifted}
          className="envol"
          src={lift.src}
          alt=""
          style={{ left: lift.from.left, top: lift.from.top, width: lift.from.width, height: lift.from.height }}
        />
      )}
    </>
  );
}
