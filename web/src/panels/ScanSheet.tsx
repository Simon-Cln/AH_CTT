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

  const [open, setOpen] = useState(entered || reducedMotion());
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
    <main className={`planche${open ? " planche--ouverte" : ""}`}>
      <div className="seuil" aria-hidden="true">
        <span className="seuil__mot">Scans</span>
        <span className="seuil__compte" ref={count}>
          00
        </span>
      </div>

      <header className="tete">
        <p className="tete__ligne">
          <span>Contrôle de carlingues</span>
          <span>Poste local · 127.0.0.1</span>
          <span>Rien ne sort de cette machine</span>
        </p>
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
    </main>
  );
}
