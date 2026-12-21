// Volet de droite : réglage de la part signalée, zone choisie, ce que valent les résultats.

import { percent, thousands } from "../geometry";
import type { State } from "../state";

type Props = {
  state: State;
  flaggedNow: number; // cases signalées au réglage courant, calculé sur place pendant le geste
  onShare(share: number): void;
  onMarks(): void;
  onStep(by: 1 | -1): void;
  onOverview(): void;
};

// Le curseur parcourt 0,1 % à 10 % sur une échelle logarithmique : les petits réglages comptent.
const MIN = 0.001;
const MAX = 0.1;
const toSlider = (share: number) => Math.log(share / MIN) / Math.log(MAX / MIN);
const fromSlider = (t: number) => MIN * Math.pow(MAX / MIN, t);

export function Controls({ state, flaggedNow, onShare, onMarks, onStep, onOverview }: Props) {
  const { result, share, marks, selection, scan, phase } = state;
  if (!scan || !result || (phase !== "rassemblement" && phase !== "exploration")) return null;
  const zone = result.zones.find((z) => z.rank === selection) ?? null;

  return (
    <aside className="volet volet--droit" aria-label="Réglage et lecture">
      <section className="volet__corps">
        <label className="etiquette" htmlFor="part">
          Part de la pièce signalée
        </label>
        <p className="chiffre">{percent(share)}</p>
        <input
          id="part"
          className="curseur"
          type="range"
          min={0}
          max={1}
          step={0.002}
          value={toSlider(share)}
          style={{ "--rempli": `${toSlider(share) * 100}%` } as React.CSSProperties}
          onChange={(event) => onShare(Number(fromSlider(Number(event.target.value)).toPrecision(3)))}
          aria-valuetext={percent(share)}
        />
        <dl className="mesures">
          <div>
            <dt>Cases signalées</dt>
            <dd>
              {thousands(flaggedNow)} / {thousands(result.part_cells)}
            </dd>
          </div>
          <div>
            <dt>Zones listées</dt>
            <dd>{thousands(result.n_zones)}</dd>
          </div>
          <div>
            <dt>Trop petites, non listées</dt>
            <dd>{thousands(result.n_zones_dropped)}</dd>
          </div>
        </dl>
        <button type="button" className="bascule" aria-pressed={!marks} onClick={onMarks}>
          {marks ? "Masquer les marques" : "Montrer les marques"} <kbd>H</kbd>
        </button>
      </section>

      {zone && (
        <section className="volet__corps fiche" aria-live="polite">
          <p className="etiquette">Zone choisie</p>
          <p className="chiffre chiffre--accent">{zone.rank}</p>
          <dl className="mesures">
            <div>
              <dt>Position dans le scan</dt>
              <dd>
                x {thousands(zone.x0)} · y {thousands(zone.y0)}
              </dd>
            </div>
            <div>
              <dt>Emprise</dt>
              <dd>
                {thousands(zone.x1 - zone.x0)} × {thousands(zone.y1 - zone.y0)} px
              </dd>
            </div>
            <div>
              <dt>Surface signalée</dt>
              <dd>
                {thousands(zone.area_px)} px² · {thousands(zone.n_cells)} cases
              </dd>
            </div>
            <div>
              <dt>Score</dt>
              <dd>{zone.score.toFixed(2).replace(".", ",")}</dd>
            </div>
          </dl>
          <div className="pas">
            <button type="button" onClick={() => onStep(-1)} disabled={zone.rank <= 1}>
              <kbd>↑</kbd> Précédente
            </button>
            <button type="button" onClick={() => onStep(1)} disabled={zone.rank >= result.zones.length}>
              Suivante <kbd>↓</kbd>
            </button>
            <button type="button" onClick={onOverview}>
              Pièce entière <kbd>Échap</kbd>
            </button>
          </div>
        </section>
      )}

      <section className="volet__corps lecture">
        {result.warnings.map((warning) => (
          <p key={warning} className="avis">
            {warning}
          </p>
        ))}
        <details>
          <summary className="etiquette">Ce que valent ces résultats</summary>
          <ul>
            {result.reading.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      </section>
    </aside>
  );
}
