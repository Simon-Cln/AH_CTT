// Volet de droite : le réglage, la comparaison avec l'annotateur, la zone choisie. Des chiffres
// et des libellés ; les explications sont dans l'aide.

import { percent, thousands } from "../geometry";
import type { State } from "../state";

type Props = {
  state: State;
  flaggedNow: number; // cases signalées au réglage courant, calculé sur place pendant le geste
  /** Annotations de ce scan recoupées par une zone, ou null si le scan n'en a pas. */
  matched: { found: number; total: number } | null;
  onShare(share: number): void;
  onStep(by: 1 | -1): void;
  onOverview(): void;
};

// Le curseur parcourt 0,1 % à 10 % sur une échelle logarithmique : les petits réglages comptent.
const MIN = 0.001;
const MAX = 0.1;
const toSlider = (share: number) => Math.log(share / MIN) / Math.log(MAX / MIN);
const fromSlider = (t: number) => MIN * Math.pow(MAX / MIN, t);
const STOPS = [0.001, 0.01, 0.1];

export function Controls({ state, flaggedNow, matched, onShare, onStep, onOverview }: Props) {
  const { result, share, selection, scan, phase } = state;
  if (!scan || !result || (phase !== "rassemblement" && phase !== "exploration")) return null;
  const zone = result.zones.find((z) => z.rank === selection) ?? null;
  const [whole, decimals] = percent(share).replace(/\s*%/, "").split(",");

  return (
    <aside className="volet volet--droit" aria-label="Réglage et lecture">
      <section className="volet__corps">
        <label className="etiquette" htmlFor="part">
          Part signalée
        </label>
        <p className="grand">
          {whole}
          <span>,{decimals} %</span>
        </p>
        <div className="reglage">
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
          <div className="reglage__crans" aria-hidden="true">
            {STOPS.map((stop) => (
              <span key={stop} style={{ left: `${toSlider(stop) * 100}%` }}>
                {String(stop * 100).replace(".", ",")}
              </span>
            ))}
          </div>
        </div>
        <dl className="mesures">
          <div>
            <dt>Cases</dt>
            <dd>
              {thousands(flaggedNow)} / {thousands(result.part_cells)}
            </dd>
          </div>
          <div>
            <dt>Zones</dt>
            <dd>
              {thousands(result.n_zones)}
              {result.n_zones_dropped > 0 && <em> + {thousands(result.n_zones_dropped)} trop petites</em>}
            </dd>
          </div>
          <div>
            <dt>Annotations recoupées</dt>
            <dd>{matched ? `${matched.found} / ${matched.total}` : "aucune sur ce scan"}</dd>
          </div>
        </dl>
        {result.warnings.map((warning) => (
          <p key={warning} className="avis">
            {warning}
          </p>
        ))}
      </section>

      {zone && (
        <section className="volet__corps choisie" aria-live="polite" key={zone.rank}>
          <p className="etiquette">Zone</p>
          <p className="grand">{zone.rank}</p>
          <dl className="mesures">
            <div>
              <dt>Position</dt>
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
              <dt>Score</dt>
              <dd>{zone.score.toFixed(2).replace(".", ",")}</dd>
            </div>
          </dl>
          <div className="pas">
            <button type="button" onClick={() => onStep(-1)} disabled={zone.rank <= 1} aria-label="Zone précédente">
              ↑
            </button>
            <button type="button" onClick={() => onStep(1)} disabled={zone.rank >= result.zones.length} aria-label="Zone suivante">
              ↓
            </button>
            <button type="button" onClick={onOverview}>
              Pièce entière
            </button>
          </div>
        </section>
      )}
    </aside>
  );
}
