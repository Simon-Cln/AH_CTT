// Accueil. Un rotor se lance pendant que les scans se comptent, puis la page se découvre :
// un titre maigre, le disque du rotor, et les panneaux avec leurs scans en bandes couchées.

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

const two = (n: number) => String(n).padStart(2, "0");

export function ScanSheet({ scans, modelReady, onOpen }: Props) {
  const panels = new Map<string, Scan[]>();
  for (const scan of scans) panels.set(scan.panel_id, [...(panels.get(scan.panel_id) ?? []), scan]);
  const analysed = scans.filter((s) => s.status === "analyse").length;
  const annotated = scans.reduce((n, s) => n + s.annotated, 0);

  const [open, setOpen] = useState(entered || reducedMotion());
  const [tucked, setTucked] = useState(false);
  const count = useRef<HTMLSpanElement>(null);
  const starter = useRef<SVGGElement>(null);
  const disc = useRef<SVGGElement>(null);

  // Ouverture : le rotor prend ses tours pendant que le compte des scans monte.
  useEffect(() => {
    if (open || scans.length === 0) return;
    const run = { n: 0, turns: 0 };
    const tween = gsap.to(run, {
      n: scans.length,
      turns: 2.5,
      duration: 1.5,
      ease: "power2.in",
      onUpdate: () => {
        if (count.current) count.current.textContent = two(Math.round(run.n));
        starter.current?.setAttribute("transform", `rotate(${run.turns * 360})`);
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

  // Le rotor de la page tourne au ralenti, et prend de la vitesse quand on fait défiler.
  useEffect(() => {
    if (reducedMotion()) return;
    let angle = 0;
    let boost = 0;
    let last = window.scrollY;
    const tick = () => {
      const y = window.scrollY;
      boost = Math.min(14, boost * 0.94 + Math.abs(y - last) * 0.05);
      last = y;
      angle = (angle + 0.12 + boost) % 360;
      disc.current?.setAttribute("transform", `rotate(${angle})`);
    };
    gsap.ticker.add(tick);
    return () => gsap.ticker.remove(tick);
  }, []);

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
      <div className="seuil" aria-hidden="true">
        <Rotor ref={starter} className="seuil__rotor" />
        <span className="seuil__compte" ref={count}>
          00
        </span>
      </div>

      <header className={`entete${tucked ? " entete--rentree" : ""}`}>
        <a className="entete__marque" href="#haut">
          <Rotor className="entete__rotor" />
          Ressuage
        </a>
        <nav className="entete__menu" aria-label="Sections">
          <a href="#planche">Scans</a>, <a href="#methode">Méthode</a>, <a href="#donnees">Données</a>
        </nav>
        <p className="entete__etat">{modelReady ? "Détecteur prêt" : "Détecteur absent"}</p>
      </header>

      <section className="tete">
        <Rotor ref={disc} detail blades={5} className="tete__rotor" />
        <h1 className="titre">
          <span className="titre__masque">
            <span>Ressuage</span>
          </span>
          <span className="titre__masque titre__masque--second">
            <span>numérique</span>
          </span>
        </h1>
        <div className="tete__bas">
          <p className="tete__texte">Contrôle des carlingues d'hélicoptère, sur ce poste.</p>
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
              <dt>Contrôlés</dt>
              <dd>{two(analysed)}</dd>
            </div>
          </dl>
        </div>
        {!modelReady && (
          <p className="avis">
            Le modèle de détection n'a pas encore été produit : les pièces se parcourent, mais le contrôle ne peut
            pas être lancé. Voir le README.
          </p>
        )}
      </section>

      <div id="planche" />
      {[...panels.entries()].map(([panel, list], index) => (
        <section key={panel} className="panneau" aria-label={`Panneau ${panel}`}>
          <div className="panneau__tete">
            <span className="panneau__indice">{two(index + 1)}</span>
            <h2 className="panneau__nom">{panel.replace("_", " ")}</h2>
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
                    <span className="bande__etat">
                      {scan.status === "analyse" ? "Contrôlé" : scan.status === "en_cours" ? "En cours" : ""}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}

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
