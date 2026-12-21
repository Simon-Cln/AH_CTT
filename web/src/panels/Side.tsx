// Volet de gauche : le scan ouvert, puis l'analyse, puis la liste des zones.

import { useEffect, useRef } from "react";
import type { Zone } from "../api";
import { percent, thousands } from "../geometry";
import type { State } from "../state";

type Props = {
  state: State;
  provisional: number; // réactions au-dessus du seuil provisoire, pendant l'analyse
  onBack(): void;
  onAnalyse(): void;
  onSelect(rank: number | null): void;
  onHover(rank: number): void;
};

const SHOWN = 300; // au-delà, la liste ne se parcourt plus : on le dit

export function Side({ state, provisional, onBack, onAnalyse, onSelect, onHover }: Props) {
  const { scan, phase, progress, result, selection, error, modelReady } = state;
  const list = useRef<HTMLOListElement>(null);

  useEffect(() => {
    if (selection === null) return;
    list.current
      ?.querySelector<HTMLElement>(`[data-rang="${selection}"]`)
      ?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [selection]);

  if (!scan) return null;
  const zones = result?.zones ?? [];
  const top = zones[0]?.score ?? 1;
  const floor = zones.at(-1)?.score ?? 0;

  return (
    <aside className="volet volet--gauche" aria-label="Scan et zones">
      <header className="volet__tete">
        <button type="button" className="lien" onClick={onBack}>
          <span aria-hidden="true">←</span> Tous les scans
        </button>
        <h1 className="scan__nom">{scan.name}</h1>
        <p className="scan__mesure">
          Panneau {scan.panel_id} · {thousands(scan.height)} × {thousands(scan.width)} px
        </p>
      </header>

      {error && (
        <p className="avis" role="alert">
          {error}
        </p>
      )}

      {phase === "ouverture" && (
        <section className="volet__corps">
          <p>Ce scan n'a pas encore été analysé. La pièce se parcourt déjà : molette pour zoomer, glisser pour se déplacer.</p>
          <button type="button" className="action" onClick={onAnalyse} disabled={!modelReady}>
            Analyser ce scan
          </button>
          <p className="note">
            {modelReady
              ? "Une minute environ. La pièce reste manipulable pendant le calcul."
              : "Le modèle de détection n'a pas encore été produit."}
          </p>
        </section>
      )}

      {phase === "analyse" && progress && (
        <section className="volet__corps" aria-live="polite">
          <p className="etiquette">Analyse en cours</p>
          <p className="chiffre">
            {progress.preparing || progress.total === 0 ? "—" : percent(progress.done / progress.total, 0)}
          </p>
          <dl className="mesures">
            <div>
              <dt>Tuiles parcourues</dt>
              <dd>
                {thousands(progress.done)} / {progress.total ? thousands(progress.total) : "—"}
              </dd>
            </div>
            <div>
              <dt>Réactions retenues pour l'instant</dt>
              <dd>{thousands(provisional)}</dd>
            </div>
          </dl>
          <p className="note">
            {progress.preparing
              ? "Préparation du détecteur…"
              : "Le trait orange montre où en est le calcul. Ce qui est derrière lui est analysé."}
          </p>
        </section>
      )}

      {(phase === "rassemblement" || phase === "exploration") && result && (
        <section className="volet__corps volet__corps--liste">
          <p className="etiquette">
            Zones suspectes <span className="etiquette__compte">{thousands(result.n_zones)}</span>
          </p>
          {zones.length === 0 ? (
            <p className="note">Rien n'est signalé à ce réglage. Augmentez la part signalée pour voir des zones.</p>
          ) : (
            <ol className="zones" ref={list}>
              {zones.slice(0, SHOWN).map((zone, k) => (
                <ZoneRow
                  key={zone.rank}
                  zone={zone}
                  delay={phase === "rassemblement" ? Math.min(k * 22, 1300) : 0}
                  chosen={zone.rank === selection}
                  level={top > floor ? (zone.score - floor) / (top - floor) : 1}
                  onSelect={onSelect}
                  onHover={onHover}
                />
              ))}
            </ol>
          )}
          {zones.length > SHOWN && (
            <p className="note">
              Les {SHOWN} premières zones sont listées, sur {thousands(zones.length)}. Les autres restent visibles sur la
              pièce.
            </p>
          )}
        </section>
      )}
    </aside>
  );
}

function ZoneRow(props: {
  zone: Zone;
  delay: number;
  chosen: boolean;
  level: number;
  onSelect(rank: number | null): void;
  onHover(rank: number): void;
}) {
  const { zone, delay, chosen, level, onSelect, onHover } = props;
  return (
    <li>
      <button
        type="button"
        className={`zone${chosen ? " zone--choisie" : ""}`}
        data-rang={zone.rank}
        aria-pressed={chosen}
        style={{ animationDelay: `${delay}ms` }}
        onClick={() => onSelect(chosen ? null : zone.rank)}
        onPointerEnter={() => onHover(zone.rank)}
        onFocus={() => onHover(zone.rank)}
      >
        <span className="zone__rang">{zone.rank}</span>
        <span className="zone__lieu">
          x {thousands(zone.x0)} · y {thousands(zone.y0)}
        </span>
        <span className="zone__taille">
          {thousands(zone.x1 - zone.x0)} × {thousands(zone.y1 - zone.y0)} px
        </span>
        <span className="zone__force" aria-hidden="true">
          <span style={{ transform: `scaleX(${0.08 + 0.92 * level})` }} />
        </span>
      </button>
    </li>
  );
}
