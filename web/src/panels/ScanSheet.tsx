// Accueil : un index et une scène, sur un seul écran. À gauche, les panneaux en tableau de
// texte ; à droite, les scans du panneau survolé, en bandes couchées. On choisit un panneau,
// puis une pièce. Pas de titre géant : les pièces sont le sujet.

import gsap from "gsap";
import { useEffect, useRef, useState } from "react";
import { type Scan, overviewUrl } from "../api";
import { thousands } from "../geometry";
import { reducedMotion } from "../motion";
import { Rotor } from "../Rotor";

type Props = {
  scans: Scan[];
  modelReady: boolean;
  onOpen(scan: Scan, image: HTMLImageElement): void;
};

let entered = false; // l'ouverture ne joue qu'une fois par visite
let remembered: string | null = null; // panneau affiché en dernier : on y revient en fermant un scan

const two = (n: number) => String(n).padStart(2, "0");

export function ScanSheet({ scans, modelReady, onOpen }: Props) {
  const panels = new Map<string, Scan[]>();
  for (const scan of scans) panels.set(scan.panel_id, [...(panels.get(scan.panel_id) ?? []), scan]);
  const names = [...panels.keys()];
  const annotated = scans.reduce((n, s) => n + s.annotated, 0);

  const [open, setOpen] = useState(entered || reducedMotion());
  const [chosen, setChosen] = useState<string | null>(remembered);
  const [tucked, setTucked] = useState(false);
  const count = useRef<HTMLSpanElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const active = chosen && panels.has(chosen) ? chosen : (names[0] ?? null);
  const shown = active ? panels.get(active)! : [];
  remembered = active;

  // Ouverture : le compte des scans monte le long d'un filet, puis la page se découvre.
  useEffect(() => {
    if (open || scans.length === 0) return;
    const run = { n: 0 };
    const tween = gsap.to(run, {
      n: scans.length,
      duration: 1.1,
      ease: "expo.inOut",
      onUpdate: () => {
        if (count.current) count.current.textContent = two(Math.round(run.n));
        if (line.current) line.current.style.transform = `scaleX(${run.n / scans.length})`;
      },
      onComplete: () => {
        entered = true;
        setOpen(true);
      },
    });
    return () => {
      tween.kill();
    };
  }, [open, scans.length]);

  // L'en-tête s'efface quand on descend et revient dès qu'on remonte.
  useEffect(() => {
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      setTucked(y > last && y > 120);
      last = y;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const move = (by: number) => {
    const k = names.indexOf(active ?? "");
    const next = names[Math.max(0, Math.min(names.length - 1, k + by))];
    setChosen(next);
    document.querySelector<HTMLElement>(`[data-panneau="${next}"]`)?.focus();
  };

  return (
    <main className={`planche${open ? " planche--ouverte" : ""}`} id="haut">
      <div className="seuil" aria-hidden="true">
        <span className="seuil__compte" ref={count}>
          00
        </span>
        <span className="seuil__filet" ref={line} />
      </div>

      <header className={`entete${tucked ? " entete--rentree" : ""}`}>
        <a className="entete__marque" href="#haut">
          <Rotor className="entete__rotor" />
          Ressuage
        </a>
        <nav className="entete__menu" aria-label="Sections">
          <a href="#haut">Pièces</a>, <a href="#methode">Méthode</a>, <a href="#donnees">Données</a>
        </nav>
        <p className="entete__etat">{modelReady ? "Détecteur prêt" : "Détecteur absent"}</p>
      </header>

      <section className="accueil">
        <div className="index">
          <h1 className="index__titre">Contrôle des carlingues</h1>
          <div className="index__tete" aria-hidden="true">
            <span />
            <span>Panneau</span>
            <span>Scans</span>
            <span>Contrôlés</span>
            <span>Annotations</span>
          </div>
          <ul
            className="index__liste"
            onKeyDown={(event) => {
              if (event.key === "ArrowDown") move(1);
              else if (event.key === "ArrowUp") move(-1);
              else return;
              event.preventDefault();
            }}
          >
            {names.map((panel, k) => {
              const list = panels.get(panel)!;
              const done = list.filter((s) => s.status === "analyse").length;
              const marks = list.reduce((n, s) => n + s.annotated, 0);
              return (
                <li key={panel} style={{ "--i": k } as React.CSSProperties}>
                  <button
                    type="button"
                    data-panneau={panel}
                    className={`index__ligne${panel === active ? " index__ligne--active" : ""}`}
                    aria-current={panel === active}
                    onPointerEnter={() => setChosen(panel)}
                    onFocus={() => setChosen(panel)}
                    onClick={() => setChosen(panel)}
                  >
                    <span className="index__num">{two(k + 1)}</span>
                    <span className="index__nom">{panel.replace("_", " ")}</span>
                    <span>{list.length}</span>
                    <span>{done || "—"}</span>
                    <span>{marks || "—"}</span>
                  </button>
                </li>
              );
            })}
          </ul>
          {!modelReady && (
            <p className="avis">
              Le modèle de détection n'a pas encore été produit : les pièces se parcourent, mais le contrôle ne
              peut pas être lancé. Voir le README.
            </p>
          )}
        </div>

        {active && (
          <div className="scene" key={active} data-nombre={shown.length > 2 ? "plusieurs" : "peu"}>
            <ul className="scene__bandes">
              {shown.map((scan, k) => (
                <li key={scan.id} style={{ "--i": k } as React.CSSProperties}>
                  <button
                    type="button"
                    className="bande"
                    onClick={(event) => onOpen(scan, event.currentTarget.querySelector("img")!)}
                  >
                    <span
                      className="bande__image"
                      style={{ aspectRatio: `${Math.max(scan.width, scan.height)} / ${Math.min(scan.width, scan.height)}` }}
                    >
                      <img src={overviewUrl(scan.id)} alt="" decoding="async" />
                    </span>
                    <span className="bande__legende">
                      <span className="bande__nom">{scan.name}</span>
                      <span className="bande__mesure">
                        {thousands(Math.max(scan.width, scan.height))} × {thousands(Math.min(scan.width, scan.height))}
                      </span>
                      <span className="bande__etat">
                        {scan.status === "analyse" ? "Contrôlé" : scan.status === "en_cours" ? "En cours" : "À contrôler"}
                      </span>
                      <span className="bande__fleche" aria-hidden="true">
                        →
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <footer className="pied">
        <div className="pied__colonnes">
          <section id="methode">
            <h2>Méthode</h2>
            <ol>
              <li>Le détecteur donne une réponse à chaque case de 32 px. Les plus fortes sont signalées.</li>
              <li>Les cases voisines forment une zone. Une zone est suspecte ; ce n'est pas un défaut certifié.</li>
              <li>L'annotateur n'a marqué que les plus gros défauts : une zone sans annotation n'est pas une erreur.</li>
              <li>Sur un panneau qui a servi à l'apprentissage, le résultat est optimiste.</li>
            </ol>
          </section>
          <section id="donnees">
            <h2>Données</h2>
            <dl className="touches">
              <div>
                <dt>{two(scans.length)}</dt>
                <dd>scans</dd>
              </div>
              <div>
                <dt>{two(panels.size)}</dt>
                <dd>panneaux</dd>
              </div>
              <div>
                <dt>{annotated}</dt>
                <dd>défauts annotés</dd>
              </div>
            </dl>
          </section>
          <section>
            <h2>Poste</h2>
            <p>Tout tourne sur cette machine. Aucune image, aucun résultat n'en sort.</p>
          </section>
        </div>
        <p className="pied__mot" aria-hidden="true">
          Ressuage
          <Rotor className="pied__rotor" blades={5} />
          numérique
        </p>
        <div className="pied__bas">
          <span>Détection de défauts sur carlingues d'hélicoptère</span>
          <a href="#haut">
            Haut de page <span aria-hidden="true">↑</span>
          </a>
        </div>
      </footer>
    </main>
  );
}
