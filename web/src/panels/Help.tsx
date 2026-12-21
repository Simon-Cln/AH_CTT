// Aide : tout ce qui s'explique est ici, et nulle part ailleurs à l'écran.

const KEYS: [string, string][] = [
  ["↓ ↑", "Zone suivante, précédente"],
  ["Échap", "Pièce entière"],
  ["H", "Taches et cercles"],
  ["R", "Révélateur"],
  ["A", "Annotations : superposées, puis en rideau"],
  ["L", "Lampe rasante"],
  ["M", "Pied à coulisse"],
  ["Espace", "Ronde d'inspection"],
  ["S", "Crépitement"],
  ["?", "Cette aide"],
];

const METHOD = [
  "Le détecteur donne une réponse à chaque case de 32 px. Les plus fortes sont signalées, selon la part choisie.",
  "Les cases voisines forment une zone. Une zone est suspecte ; ce n'est pas un défaut certifié.",
  "Les taches sont un dessin des cases signalées ; les zones et leurs mesures sont exactes.",
  "L'annotateur n'a marqué que les plus gros défauts : une zone sans annotation n'est pas une erreur.",
  "En bas, cliquer sur le tracé y amène la vue ; tirer dessus relit le balayage.",
];

export function Help({ reading, onClose }: { reading: string[]; onClose(): void }) {
  return (
    <div className="aide" role="dialog" aria-modal="true" aria-label="Aide" onClick={onClose}>
      <div className="aide__feuille" onClick={(event) => event.stopPropagation()}>
        <button type="button" className="aide__fermer" onClick={onClose} aria-label="Fermer l'aide" autoFocus>
          Fermer
        </button>
        <section>
          <h2>Clavier</h2>
          <dl className="touches">
            {KEYS.map(([key, role]) => (
              <div key={key}>
                <dt>{key}</dt>
                <dd>{role}</dd>
              </div>
            ))}
          </dl>
        </section>
        <section>
          <h2>Lire les résultats</h2>
          <ol>
            {[...METHOD, ...reading].map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ol>
        </section>
      </div>
    </div>
  );
}
