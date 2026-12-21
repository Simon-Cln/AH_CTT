// Accueil : la planche des scans. Chaque pièce est une bande couchée ; on l'ouvre en cliquant.

import { type Scan, overviewUrl } from "../api";
import { thousands } from "../geometry";

type Props = {
  scans: Scan[];
  modelReady: boolean;
  onOpen(scan: Scan, image: HTMLImageElement): void;
};

export function ScanSheet({ scans, modelReady, onOpen }: Props) {
  const panels = new Map<string, Scan[]>();
  for (const scan of scans) panels.set(scan.panel_id, [...(panels.get(scan.panel_id) ?? []), scan]);
  const analysed = scans.filter((s) => s.status === "analyse").length;

  return (
    <main className="planche">
      <header className="planche__tete">
        <p className="marque">
          <span className="marque__pastille" aria-hidden="true" />
          Inspection
        </p>
        <h1>Scans de carlingue</h1>
        <p className="planche__resume">
          {scans.length} scans sur {panels.size} panneaux, {analysed} déjà analysé{analysed > 1 ? "s" : ""}.
          Choisissez une pièce pour la parcourir et y chercher les zones suspectes.
        </p>
        {!modelReady && (
          <p className="avis">
            Le modèle de détection n'a pas encore été produit : vous pouvez parcourir les pièces, mais pas
            lancer d'analyse. Voir « Détecter les zones suspectes » dans le README.
          </p>
        )}
      </header>

      {[...panels.entries()].map(([panel, list]) => (
        <section key={panel} className="panneau" aria-label={`Panneau ${panel}`}>
          <h2 className="panneau__nom">
            <span className="etiquette">Panneau</span>
            {panel}
          </h2>
          <ul className="panneau__scans">
            {list.map((scan) => (
              <li key={scan.id}>
                <button
                  type="button"
                  className="bande"
                  onClick={(event) => onOpen(scan, event.currentTarget.querySelector("img")!)}
                >
                  <span
                    className="bande__image"
                    style={{ aspectRatio: `${Math.max(scan.width, scan.height)} / ${Math.min(scan.width, scan.height)}` }}
                  >
                    <img src={overviewUrl(scan.id)} alt="" loading="lazy" decoding="async" />
                  </span>
                  <span className="bande__legende">
                    <span className="bande__nom">{scan.name}</span>
                    <span className="bande__mesure">
                      {thousands(Math.max(scan.width, scan.height))} × {thousands(Math.min(scan.width, scan.height))} px
                    </span>
                    <span className={`bande__etat${scan.status === "analyse" ? " bande__etat--fait" : ""}`}>
                      {scan.status === "analyse" ? "analysé" : scan.status === "en_cours" ? "analyse en cours" : "à analyser"}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
