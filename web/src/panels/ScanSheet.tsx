// Accueil : la planche des scans. Un compteur ouvre la page, puis chaque panneau porte son
// marquage au pochoir, comme sur une tôle, et ses scans en bandes couchées.

import gsap from "gsap";
import { useEffect, useRef, useState } from "react";
import { type Scan, overviewUrl } from "../api";
import { thousands } from "../geometry";
import { reducedMotion } from "../motion";

type Props = {
  scans: Scan[];
  modelReady: boolean;
  onOpen(scan: Scan, image: HTMLImageElement): void;
};

let entered = false; // le compteur ne joue qu'une fois par visite

const two = (n: number) => String(n).padStart(2, "0");

export function ScanSheet({ scans, modelReady, onOpen }: Props) {
  const panels = new Map<string, Scan[]>();
  for (const scan of scans) panels.set(scan.panel_id, [...(panels.get(scan.panel_id) ?? []), scan]);
  const analysed = scans.filter((s) => s.status === "analyse").length;

  const annotated = scans.reduce((n, s) => n + s.annotated, 0);
  const [open, setOpen] = useState(entered || reducedMotion());
  const [tucked, setTucked] = useState(false);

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
  const count = useRef<HTMLSpanElement>(null);
  const disc = useRef<HTMLSpanElement>(null);

  // Seuil : le compte des scans monte, puis la page se découvre.
  useEffect(() => {
    if (open || scans.length === 0) return;
    const counter = { n: 0 };
    const tween = gsap.to(counter, {
      n: scans.length,
      duration: 1.1,
      ease: "expo.inOut",
      onUpdate: () => {
        if (count.current) count.current.textContent = two(Math.round(counter.n));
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

  // La tache rouge du titre suit le pointeur, avec retard.
  useEffect(() => {
    if (reducedMotion() || !disc.current) return;
    const x = gsap.quickTo(disc.current, "x", { duration: 1.2, ease: "expo.out" });
    const y = gsap.quickTo(disc.current, "y", { duration: 1.2, ease: "expo.out" });
    const onMove = (event: PointerEvent) => {
      x((event.clientX / window.innerWidth - 0.5) * 90);
      y((event.clientY / window.innerHeight - 0.5) * 60);
    };
    window.addEventListener("pointermove", onMove);
    return () => window.removeEventListener("pointermove", onMove);
  }, []);

  // Chaque panneau se découvre en entrant à l'écran.
  useEffect(() => {
    if (!open) return;
    const rows = document.querySelectorAll(".panneau");
    const watcher = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add("panneau--vu");
            watcher.unobserve(entry.target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px" },
    );
    rows.forEach((row) => watcher.observe(row));
    return () => watcher.disconnect();
  }, [open, scans.length]);

  return (
    <main className={`planche${open ? " planche--ouverte" : ""}`} id="haut">
      <header className={`entete${tucked ? " entete--rentree" : ""}`}>
        <a className="entete__marque" href="#haut">
          <span className="entete__pastille" aria-hidden="true" />
          Ressuage
        </a>
        <nav className="entete__menu" aria-label="Sections">
          <a href="#planche">
            Planche <sup>{two(scans.length)}</sup>
          </a>
          <a href="#methode">Méthode</a>
          <a href="#clavier">Clavier</a>
        </nav>
        <p className="entete__etat">
          <span className={`entete__temoin${modelReady ? " entete__temoin--pret" : ""}`} aria-hidden="true" />
          {modelReady ? "Détecteur prêt" : "Détecteur absent"} · poste local
        </p>
      </header>

      <div className="seuil" aria-hidden="true">
        <span className="seuil__mot">Scans</span>
        <span className="seuil__compte" ref={count}>
          00
        </span>
      </div>

      <header className="tete">
        <h1 className="titre">
          <span className="titre__masque">
            <span>Ressuage</span>
          </span>
          <span className="titre__masque titre__masque--creux">
            <span>numérique</span>
          </span>
        </h1>
        <span className="tete__tache" ref={disc} aria-hidden="true" />
        <div className="tete__bas">
          <p className="tete__texte">
            Le détecteur parcourt chaque pièce comme un contrôle par ressuage : un voile blanc de révélateur, puis
            le rouge qui ressort là où la surface réagit. Choisissez une pièce.
          </p>
          <dl className="tete__chiffres">
            <div>
              <dt>Scans</dt>
              <dd>{two(scans.length)}</dd>
            </div>
            <div>
              <dt>Panneaux</dt>
              <dd>{two(panels.size)}</dd>
            </div>
            <div>
              <dt>Analysés</dt>
              <dd className={analysed ? "rouge" : undefined}>{two(analysed)}</dd>
            </div>
          </dl>
        </div>
        {!modelReady && (
          <p className="avis">
            Le modèle de détection n'a pas encore été produit : vous pouvez parcourir les pièces, mais pas lancer
            d'analyse. Voir « Détecter les zones suspectes » dans le README.
          </p>
        )}
      </header>

      <div id="planche" />
      {[...panels.entries()].map(([panel, list], index) => (
        <section key={panel} className="panneau" aria-label={`Panneau ${panel}`}>
          <div className="panneau__tete">
            <span className="panneau__indice">
              {two(index + 1)} / {two(panels.size)}
            </span>
            <h2 className="panneau__nom">{panel.replace("_", " ")}</h2>
            <span className="panneau__compte">
              {list.length} scan{list.length > 1 ? "s" : ""}
            </span>
          </div>
          <ul className="panneau__scans">
            {list.map((scan, k) => (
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
                    <img src={overviewUrl(scan.id)} alt="" loading="lazy" decoding="async" />
                  </span>
                  <span className="bande__legende">
                    <span className="bande__nom">{scan.name}</span>
                    <span className="bande__mesure">
                      {thousands(Math.max(scan.width, scan.height))} × {thousands(Math.min(scan.width, scan.height))}
                    </span>
                    <span className={`bande__etat${scan.status === "analyse" ? " bande__etat--fait" : ""}`}>
                      {scan.status === "analyse" ? "Analysé" : scan.status === "en_cours" ? "En cours" : "À analyser"}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}

      <footer className="pied">
        <div className="pied__defile" aria-hidden="true">
          <div>
            {[0, 1].map((copy) => (
              <span key={copy}>
                {[...panels.keys()].map((panel) => (
                  <i key={panel}>{panel.replace("_", " ")}</i>
                ))}
              </span>
            ))}
          </div>
        </div>
        <div className="pied__colonnes">
          <section id="methode">
            <h2>Méthode</h2>
            <ol>
              <li>Le détecteur donne une réponse à chaque case de 32 px. Les plus fortes sont signalées, selon la part choisie.</li>
              <li>Les cases voisines forment une zone. Une zone est suspecte ; ce n'est pas un défaut certifié.</li>
              <li>L'annotateur n'a marqué que les plus gros défauts : une zone sans annotation n'est pas une erreur.</li>
              <li>Sur un panneau qui a servi à l'apprentissage, le résultat est optimiste.</li>
            </ol>
          </section>
          <section id="clavier">
            <h2>Clavier</h2>
            <dl className="touches">
              {[
                ["↓ ↑", "Zone suivante, précédente"],
                ["Échap", "Pièce entière"],
                ["H", "Taches et cercles"],
                ["R", "Révélateur"],
                ["A", "Annotations : superposées, en rideau"],
                ["L", "Lampe rasante"],
                ["M", "Pied à coulisse"],
                ["Espace", "Ronde d'inspection"],
                ["S", "Crépitement"],
              ].map(([key, role]) => (
                <div key={key}>
                  <dt>{key}</dt>
                  <dd>{role}</dd>
                </div>
              ))}
            </dl>
          </section>
          <section>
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
              <div>
                <dt>{two(analysed)}</dt>
                <dd>scans contrôlés</dd>
              </div>
            </dl>
          </section>
          <section>
            <h2>Poste</h2>
            <p>
              Tout tourne sur cette machine, à l'adresse 127.0.0.1. Aucune image, aucun résultat n'en sort ; polices
              et bibliothèques sont embarquées.
            </p>
          </section>
        </div>
        <p className="pied__mot" aria-hidden="true">
          Ressuage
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
