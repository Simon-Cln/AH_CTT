// Volet de droite : réglage de la part signalée, outils du contrôleur, zone choisie, et ce
// que valent les résultats.

import { percent, thousands } from "../geometry";
import type { State } from "../state";

type Props = {
  state: State;
  flaggedNow: number; // cases signalées au réglage courant, calculé sur place pendant le geste
  tools: ToolSpec[];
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
const STOPS = [0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1];

export type ToolSpec = { label: string; keyName: string; on: boolean; detail?: string; onToggle(): void };

function Tool(props: ToolSpec) {
  return (
    <button type="button" className={`outil${props.on ? " outil--actif" : ""}`} aria-pressed={props.on} onClick={props.onToggle}>
      <span className="outil__temoin" aria-hidden="true" />
      <span>
        {props.label}
        {props.detail && <em>{props.detail}</em>}
      </span>
      <kbd>{props.keyName}</kbd>
    </button>
  );
}

export function Controls(props: Props) {
  const { state, flaggedNow, tools, matched } = props;
  const { result, share, selection, scan, phase } = state;
  if (!scan || !result || (phase !== "rassemblement" && phase !== "exploration")) return null;
  const zone = result.zones.find((z) => z.rank === selection) ?? null;
  const [whole, decimals] = percent(share).replace(/\s*%/, "").split(",");

  return (
    <aside className="volet volet--droit" aria-label="Réglage et lecture">
      <section className="volet__corps">
        <label className="etiquette" htmlFor="part">
          Part de la pièce signalée
        </label>
        <p className="grand grand--rouge">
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
            onChange={(event) => props.onShare(Number(fromSlider(Number(event.target.value)).toPrecision(3)))}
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
            <dt>Cases signalées</dt>
            <dd>
              {thousands(flaggedNow)} / {thousands(result.part_cells)}
            </dd>
          </div>
          <div>
            <dt>Zones montrées</dt>
            <dd>{thousands(result.n_zones)}</dd>
          </div>
          <div>
            <dt>Trop petites, non montrées</dt>
            <dd>{thousands(result.n_zones_dropped)}</dd>
          </div>
        </dl>
      </section>

      <section className="volet__corps outils" aria-label="Outils">
        {tools.map((tool) => (
          <Tool key={tool.keyName} {...tool} />
        ))}
      </section>

      <section className="volet__corps" aria-label="Comparaison avec l'annotateur">
        <p className="etiquette">Annotateur et détecteur</p>
        {matched ? (
          <>
            <p className="rapport">
              <span>{matched.found}</span> / {matched.total}
            </p>
            <p className="note">
              annotations de ce scan recoupées par une zone, à ce réglage. L'annotateur n'a marqué que les plus
              gros défauts : une zone sans annotation n'est pas une erreur.
            </p>
          </>
        ) : (
          <p className="note">Ce scan n'a pas d'annotation : il n'y a rien à comparer.</p>
        )}
      </section>

      {zone && (
        <section className="volet__corps choisie" aria-live="polite" key={zone.rank}>
          <p className="etiquette">Zone choisie</p>
          <p className="grand grand--rouge">{zone.rank}</p>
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
            <button type="button" onClick={() => props.onStep(-1)} disabled={zone.rank <= 1}>
              <kbd>↑</kbd> Précédente
            </button>
            <button type="button" onClick={() => props.onStep(1)} disabled={zone.rank >= result.zones.length}>
              Suivante <kbd>↓</kbd>
            </button>
            <button type="button" onClick={props.onOverview}>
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
            <li>
              Les taches rouges sont un dessin des cases signalées ; les zones et leurs mesures, elles, sont
              exactes.
            </li>
            {result.reading.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </details>
      </section>
    </aside>
  );
}
