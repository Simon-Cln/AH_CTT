// Volet de gauche : la fiche du scan ouvert, puis l'analyse, puis la planche contact des
// zones — chaque zone y est montrée par un extrait de la surface réelle.

import { useEffect, useRef } from "react";
import { type ImageInfo, type Zone, cropUrl } from "../api";
import { percent, thousands } from "../geometry";
import { Rotor } from "../Rotor";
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
          <span aria-hidden="true">←</span> Scans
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
          <button type="button" className="action" onClick={onAnalyse} disabled={!modelReady}>
            <span>Lancer le contrôle</span>
            <span aria-hidden="true">→</span>
          </button>
          <p className="note">{modelReady ? "Environ une minute." : "Le modèle de détection n'a pas encore été produit."}</p>
        </section>
      )}

      {phase === "analyse" && progress && (
        <section className="volet__corps" aria-live="polite">
          <p className="etiquette">{progress.preparing ? "Préparation" : "Contrôle en cours"}</p>
          <div className="avance">
            <Rotor className="avance__rotor" />
            <p className="grand">
              {progress.preparing || progress.total === 0 ? "—" : percent(progress.done / progress.total, 0)}
            </p>
          </div>
          <dl className="mesures">
            <div>
              <dt>Tuiles</dt>
              <dd>
                {thousands(progress.done)} / {progress.total ? thousands(progress.total) : "—"}
              </dd>
            </div>
            <div>
              <dt>Réactions</dt>
              <dd>{thousands(provisional)}</dd>
            </div>
          </dl>
        </section>
      )}

      {(phase === "rassemblement" || phase === "exploration") && result && (
        <section className="volet__corps volet__corps--planche">
          <p className="etiquette">
            Zones suspectes <span className="etiquette__compte">{thousands(result.n_zones)}</span>
          </p>
          {zones.length === 0 ? (
            <p className="note">Rien n'est signalé à ce réglage.</p>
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
              {SHOWN} premières zones sur {thousands(zones.length)}.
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
