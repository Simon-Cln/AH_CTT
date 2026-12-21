// Volet de gauche : la fiche du scan ouvert, puis l'analyse, puis la planche contact des
// zones — chaque zone y est montrée par un extrait de la surface réelle.

import { useEffect, useRef } from "react";
import { type ImageInfo, type Zone, cropUrl } from "../api";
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

const SHOWN = 240; // au-delà, la planche ne se parcourt plus : on le dit

export function Side({ state, provisional, onBack, onAnalyse, onSelect, onHover }: Props) {
  const { scan, info, phase, progress, result, selection, error, modelReady } = state;
  const sheet = useRef<HTMLOListElement>(null);

  useEffect(() => {
    if (selection === null) return;
    sheet.current
      ?.querySelector<HTMLElement>(`[data-rang="${selection}"]`)
      ?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [selection]);

  if (!scan || !info) return null;
  const zones = result?.zones ?? [];
  const top = zones[0]?.score ?? 1;
  const floor = zones.at(-1)?.score ?? 0;
  const [stem, extension] = scan.name.split(".");

  return (
    <aside className="volet volet--gauche" aria-label="Scan et zones">
      <header className="fiche">
        <button type="button" className="retour" onClick={onBack}>
          <span aria-hidden="true">←</span> Planche des scans
        </button>
        <h1 className="fiche__nom">
          {stem.replace("_", " ")}
          {extension && <span>.{extension}</span>}
        </h1>
        <dl className="cartouche">
          <div>
            <dt>Panneau</dt>
            <dd>{scan.panel_id}</dd>
          </div>
          <div>
            <dt>Long.</dt>
            <dd>{thousands(info.width)}</dd>
          </div>
          <div>
            <dt>Larg.</dt>
            <dd>{thousands(info.height)}</dd>
          </div>
        </dl>
      </header>

      {error && (
        <p className="avis" role="alert">
          {error}
        </p>
      )}

      {phase === "ouverture" && (
        <section className="volet__corps">
          <p>
            Cette pièce n'a pas encore été contrôlée. Elle se parcourt déjà : molette pour zoomer, glisser pour se
            déplacer.
          </p>
          <button type="button" className="action" onClick={onAnalyse} disabled={!modelReady}>
            <span>Lancer le contrôle</span>
            <span aria-hidden="true">→</span>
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
          <p className="etiquette">Contrôle en cours</p>
          <p className="grand">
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
              <dt>Réactions pour l'instant</dt>
              <dd>{thousands(provisional)}</dd>
            </div>
          </dl>
          <p className="note">
            {progress.preparing
              ? "Préparation du détecteur…"
              : "Le trait rouge dépose le révélateur. Derrière lui, le rouge ressort là où la surface réagit."}
          </p>
        </section>
      )}

      {(phase === "rassemblement" || phase === "exploration") && result && (
        <section className="volet__corps volet__corps--planche">
          <p className="etiquette">
            Zones suspectes <span className="etiquette__compte">{thousands(result.n_zones)}</span>
          </p>
          {zones.length === 0 ? (
            <p className="note">Rien n'est signalé à ce réglage. Augmentez la part signalée pour voir des zones.</p>
          ) : (
            <ol className="contact" ref={sheet}>
              {zones.slice(0, SHOWN).map((zone, k) => (
                <Print
                  key={`${zone.rank}-${zone.view.join("-")}`}
                  zone={zone}
                  scanId={scan.id}
                  info={info}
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
              Les {SHOWN} premières zones sont montrées, sur {thousands(zones.length)}. Les autres restent visibles sur
              la pièce.
            </p>
          )}
        </section>
      )}
    </aside>
  );
}

function Print(props: {
  zone: Zone;
  scanId: string;
  info: ImageInfo;
  delay: number;
  chosen: boolean;
  level: number;
  onSelect(rank: number | null): void;
  onHover(rank: number): void;
}) {
  const { zone, scanId, info, delay, chosen, level, onSelect, onHover } = props;
  return (
    <li>
      <button
        type="button"
        className={`tirage${chosen ? " tirage--choisi" : ""}`}
        data-rang={zone.rank}
        aria-pressed={chosen}
        aria-label={`Zone ${zone.rank}, ${thousands(zone.x1 - zone.x0)} sur ${thousands(zone.y1 - zone.y0)} pixels`}
        style={{ animationDelay: `${delay}ms` }}
        onClick={() => onSelect(chosen ? null : zone.rank)}
        onPointerEnter={() => onHover(zone.rank)}
        onFocus={() => onHover(zone.rank)}
      >
        <span className="tirage__image">
          <img src={cropUrl(scanId, zone.view, info)} alt="" loading="lazy" decoding="async" />
        </span>
        <span className="tirage__rang">{zone.rank}</span>
        <span className="tirage__taille">
          {thousands(zone.x1 - zone.x0)} × {thousands(zone.y1 - zone.y0)}
        </span>
        <span className="tirage__force" aria-hidden="true">
          <span style={{ transform: `scaleX(${0.06 + 0.94 * level})` }} />
        </span>
      </button>
    </li>
  );
}
