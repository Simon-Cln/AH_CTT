// Règle graduée le long de la pièce, et tracé de la réponse du détecteur, comme sur un
// enregistreur de contrôle : la courbe se dessine pendant l'analyse, chaque pic est une
// réaction. Un clic y amène la vue.

import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import type { ImageInfo, Zone } from "../api";
import { thousands } from "../geometry";

export type RulerHandle = {
  /** Partie de la pièce à l'écran (pixels d'affichage, le long du grand axe). */
  setView(x0: number, x1: number): void;
  /** Avancement de l'analyse le long de la pièce (0 à 1), ou négatif pour l'effacer. */
  setSweep(position: number): void;
  /** Réponse la plus forte de chaque colonne, et seuil courant. */
  setTrace(peaks: Float32Array | null, cut: number | null): void;
  /** Texte du point sous le curseur. */
  setPoint(text: string): void;
};

type Props = {
  info: ImageInfo;
  zones: Zone[];
  selection: number | null;
  onJump(x: number): void;
  /** Relecture : position du balayage pendant qu'on tire sur la règle (0 à 1), null au relâcher. */
  onScrub(position: number | null): void;
  onSelect(rank: number): void;
};

const MARKED = 400; // zones repérées sur la règle, les plus suspectes d'abord

export const Ruler = forwardRef<RulerHandle, Props>(function Ruler({ info, zones, selection, onJump, onScrub, onSelect }, ref) {
  const pull = useRef<{ x: number; moved: boolean } | null>(null);
  const field = useRef<HTMLDivElement>(null);
  const at = (clientX: number) => {
    const box = field.current!.getBoundingClientRect();
    return Math.max(0, Math.min(1, (clientX - box.left) / box.width));
  };
  const view = useRef<HTMLSpanElement>(null);
  const sweep = useRef<HTMLSpanElement>(null);
  const point = useRef<HTMLSpanElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const trace = useRef<{ peaks: Float32Array | null; cut: number | null }>({ peaks: null, cut: null });

  const draw = () => {
    const element = canvas.current;
    if (!element) return;
    const { width, height } = element.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    element.width = Math.round(width * ratio);
    element.height = Math.round(height * ratio);
    const c = element.getContext("2d")!;
    c.setTransform(ratio, 0, 0, ratio, 0, 0);
    c.clearRect(0, 0, width, height);
    const { peaks, cut } = trace.current;
    if (!peaks) return;
    let lo = Infinity;
    let hi = -Infinity;
    for (const v of peaks) {
      if (Number.isNaN(v)) continue;
      lo = Math.min(lo, v);
      hi = Math.max(hi, v);
    }
    if (!(hi > lo)) return;
    const style = getComputedStyle(element);
    const ink = style.getPropertyValue("--encre").trim();
    const red = style.getPropertyValue("--penetrant").trim();
    const yOf = (v: number) => height - 2 - ((v - lo) / (hi - lo)) * (height - 6);
    const path = (close: boolean) => {
      c.beginPath();
      let drawing = false;
      let first = 0;
      let last = 0;
      for (let k = 0; k < peaks.length; k++) {
        const x = ((k + 0.5) / peaks.length) * width;
        if (Number.isNaN(peaks[k])) {
          drawing = false;
          continue;
        }
        if (drawing) c.lineTo(x, yOf(peaks[k]));
        else {
          c.moveTo(x, yOf(peaks[k]));
          if (first === 0) first = x;
        }
        drawing = true;
        last = x;
      }
      if (close) {
        c.lineTo(last, height);
        c.lineTo(first, height);
        c.closePath();
      }
    };
    c.lineJoin = "round";
    c.lineWidth = 1;
    c.strokeStyle = ink;
    c.globalAlpha = 0.55;
    path(false);
    c.stroke();
    c.globalAlpha = 1;
    if (cut !== null && Number.isFinite(cut) && cut < hi) {
      const y = Math.max(0, yOf(Math.max(cut, lo)));
      // au-dessus du seuil, le tracé passe au rouge
      c.save();
      c.beginPath();
      c.rect(0, 0, width, y);
      c.clip();
      c.fillStyle = red;
      c.globalAlpha = 0.16;
      path(true);
      c.fill();
      c.globalAlpha = 1;
      c.strokeStyle = red;
      c.lineWidth = 1.3;
      path(false);
      c.stroke();
      c.restore();
      c.setLineDash([2, 4]);
      c.strokeStyle = red;
      c.lineWidth = 1;
      c.beginPath();
      c.moveTo(0, y + 0.5);
      c.lineTo(width, y + 0.5);
      c.stroke();
      c.setLineDash([]);
    }
  };

  useImperativeHandle(
    ref,
    () => ({
      setView(x0, x1) {
        const a = Math.max(0, Math.min(1, x0 / info.width));
        const b = Math.max(0, Math.min(1, x1 / info.width));
        if (!view.current) return;
        view.current.style.left = `${a * 100}%`;
        view.current.style.width = `${Math.max(0.2, (b - a) * 100)}%`;
      },
      setSweep(position) {
        if (!sweep.current) return;
        sweep.current.style.opacity = position < 0 ? "0" : "1";
        sweep.current.style.left = `${Math.max(0, Math.min(1, position)) * 100}%`;
      },
      setTrace(peaks, cut) {
        trace.current = { peaks, cut };
        draw();
      },
      setPoint(text) {
        if (point.current) point.current.textContent = text;
      },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [info.width],
  );

  useEffect(() => {
    window.addEventListener("resize", draw);
    return () => window.removeEventListener("resize", draw);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Une graduation tous les 1 000 px de scan, longue tous les 5 000, chiffrée tous les 10 000.
  const step = 1000;
  const marks = Array.from({ length: Math.floor(info.width / step) + 1 }, (_, k) => k * step);

  return (
    <div
      className="regle"
      role="group"
      aria-label="Position le long de la pièce"
      onPointerDown={(event) => {
        if ((event.target as HTMLElement).closest(".repere")) return;
        pull.current = { x: event.clientX, moved: false };
        event.currentTarget.setPointerCapture(event.pointerId);
      }}
      onPointerMove={(event) => {
        if (!pull.current) return;
        if (Math.abs(event.clientX - pull.current.x) > 4) pull.current.moved = true;
        if (pull.current.moved) onScrub(at(event.clientX)); // tirer : on relit le balayage
      }}
      onPointerUp={(event) => {
        if (!pull.current) return;
        if (pull.current.moved) onScrub(null);
        else onJump(at(event.clientX) * info.width); // simple clic : la vue s'y rend
        pull.current = null;
      }}
    >
      <p className="regle__legende" aria-hidden="true">
        <span>Tracé de la réponse le long de la pièce · cliquer pour s'y rendre, tirer pour relire le balayage</span>
        <span ref={point} className="regle__point" />
      </p>
      <div className="regle__champ" ref={field}>
        <canvas ref={canvas} className="regle__trace" aria-hidden="true" />
        <div className="regle__zones">
          {zones.slice(0, MARKED).map((zone) => (
            <button
              key={zone.rank}
              type="button"
              tabIndex={-1}
              aria-label={`Zone ${zone.rank}`}
              className={`repere${zone.rank === selection ? " repere--choisi" : ""}`}
              style={{ left: `${((zone.view[0] + zone.view[2]) / 2 / info.width) * 100}%` }}
              onClick={(event) => {
                event.stopPropagation();
                onSelect(zone.rank);
              }}
            />
          ))}
        </div>
        <div className="regle__graduations" aria-hidden="true">
          {marks.map((x) => (
            <span
              key={x}
              className={`graduation${x % 10000 === 0 ? " graduation--chiffree" : x % 5000 === 0 ? " graduation--longue" : ""}`}
              style={{ left: `${(x / info.width) * 100}%` }}
            >
              {x % 10000 === 0 && <span>{thousands(x)}</span>}
            </span>
          ))}
        </div>
        <span ref={view} className="regle__vue" aria-hidden="true" />
        <span ref={sweep} className="regle__trait" aria-hidden="true" style={{ opacity: 0 }} />
      </div>
    </div>
  );
});
