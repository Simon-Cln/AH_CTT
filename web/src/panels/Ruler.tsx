// Règle graduée le long de la pièce : repère d'ensemble, avancement de l'analyse, position
// des zones. Un clic y amène la vue.

import { forwardRef, useImperativeHandle, useRef } from "react";
import type { ImageInfo, Zone } from "../api";
import { thousands } from "../geometry";

export type RulerHandle = {
  /** Partie de la pièce à l'écran (pixels d'affichage, le long du grand axe). */
  setView(x0: number, x1: number): void;
  /** Avancement de l'analyse le long de la pièce (0 à 1), ou négatif pour l'effacer. */
  setSweep(position: number): void;
};

type Props = {
  info: ImageInfo;
  zones: Zone[];
  selection: number | null;
  onJump(x: number): void;
  onSelect(rank: number): void;
};

const MARKED = 400; // zones repérées sur la règle, les plus suspectes d'abord

export const Ruler = forwardRef<RulerHandle, Props>(function Ruler({ info, zones, selection, onJump, onSelect }, ref) {
  const view = useRef<HTMLSpanElement>(null);
  const sweep = useRef<HTMLSpanElement>(null);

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
    }),
    [info.width],
  );

  // Une graduation tous les 5 000 px de scan, chiffrée tous les 10 000.
  const step = 5000;
  const marks = Array.from({ length: Math.floor(info.width / step) + 1 }, (_, k) => k * step);
  const top = zones[0]?.score ?? 1;
  const floor = zones.at(-1)?.score ?? 0;

  return (
    <div
      className="regle"
      role="group"
      aria-label="Position le long de la pièce"
      onClick={(event) => {
        const box = event.currentTarget.getBoundingClientRect();
        onJump(((event.clientX - box.left) / box.width) * info.width);
      }}
    >
      <div className="regle__graduations" aria-hidden="true">
        {marks.map((x) => (
          <span key={x} className={`graduation${x % (2 * step) === 0 ? " graduation--chiffree" : ""}`} style={{ left: `${(x / info.width) * 100}%` }}>
            {x % (2 * step) === 0 && <span>{thousands(x)}</span>}
          </span>
        ))}
      </div>
      <div className="regle__zones">
        {zones.slice(0, MARKED).map((zone) => {
          const level = top > floor ? (zone.score - floor) / (top - floor) : 1;
          const centre = (zone.view[0] + zone.view[2]) / 2;
          return (
            <button
              key={zone.rank}
              type="button"
              tabIndex={-1}
              aria-label={`Zone ${zone.rank}`}
              className={`repere${zone.rank === selection ? " repere--choisi" : ""}`}
              style={{ left: `${(centre / info.width) * 100}%`, height: `${22 + 56 * level}%` }}
              onClick={(event) => {
                event.stopPropagation();
                onSelect(zone.rank);
              }}
            />
          );
        })}
      </div>
      <span ref={view} className="regle__vue" aria-hidden="true" />
      <span ref={sweep} className="regle__trait" aria-hidden="true" style={{ opacity: 0 }} />
      <span className="regle__unite" aria-hidden="true">
        px le long du scan
      </span>
    </div>
  );
});
