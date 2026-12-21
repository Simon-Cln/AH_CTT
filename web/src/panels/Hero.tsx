// Haut de l'accueil : une planche qui montre l'outil au lieu de le décrire. Une pièce sur toute
// la largeur ; dessous, aligné, le tracé de la réponse du détecteur ; dessous encore, les zones
// trouvées, chacune reliée par un filet à son emplacement sur la pièce. Le trait de contrôle
// passe en boucle — et suit la souris dès qu'on survole la pièce : on balaye soi-même.

import gsap from "gsap";
import { useEffect, useRef, useState } from "react";
import { type ImageInfo, type Scan, type Zone, cropUrl, fetchHeat, fetchZones, overviewUrl } from "../api";
import { columnPeaks, cutFor, normalize, sortedPart } from "../geometry";
import { reducedMotion } from "../motion";
import { HeatLayer, type HeatUniforms } from "../viewer/heatLayer";

type Props = {
  scan: Scan | null; // une pièce déjà contrôlée si possible
  onOpen(scan: Scan, image: HTMLImageElement): void;
};

const PRINTS = 6;

function token(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function tokenRgb(name: string): [number, number, number] {
  const hex = token(name).replace("#", "");
  return [0, 2, 4].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255) as [number, number, number];
}

export function Hero({ scan, onOpen }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const trace = useRef<HTMLCanvasElement>(null);
  const image = useRef<HTMLImageElement>(null);
  const line = useRef<HTMLSpanElement>(null);
  const board = useRef<HTMLDivElement>(null);
  const [zones, setZones] = useState<Zone[]>([]);
  const done = scan?.status === "analyse";
  const long = scan ? Math.max(scan.width, scan.height) : 1;
  const short = scan ? Math.min(scan.width, scan.height) : 1;

  useEffect(() => {
    if (!scan || !canvas.current) return;
    const element = canvas.current;
    let layer: HeatLayer | null = null;
    let peaks: Float32Array | null = null;
    let alive = true;
    const uniforms: HeatUniforms = { cut: null, top: 1, floor: 0, marks: 1, veil: 0.3, reveal: 1, sweep: 0, split: -1 };

    const drawTrace = (at: number) => {
      const target = trace.current;
      if (!target || !peaks) return;
      const { width, height } = target.getBoundingClientRect();
      const ratio = window.devicePixelRatio || 1;
      if (target.width !== Math.round(width * ratio)) {
        target.width = Math.round(width * ratio);
        target.height = Math.round(height * ratio);
      }
      const c = target.getContext("2d")!;
      c.setTransform(ratio, 0, 0, ratio, 0, 0);
      c.clearRect(0, 0, width, height);
      let lo = Infinity;
      let hi = -Infinity;
      for (const v of peaks) {
        if (Number.isNaN(v)) continue;
        lo = Math.min(lo, v);
        hi = Math.max(hi, v);
      }
      if (!(hi > lo)) return;
      const yOf = (v: number) => height - 1 - ((v - lo) / (hi - lo)) * (height - 4);
      const path = () => {
        c.beginPath();
        let drawing = false;
        for (let k = 0; k < peaks!.length; k++) {
          if (Number.isNaN(peaks![k])) {
            drawing = false;
            continue;
          }
          const x = ((k + 0.5) / peaks!.length) * width;
          if (drawing) c.lineTo(x, yOf(peaks![k]));
          else c.moveTo(x, yOf(peaks![k]));
          drawing = true;
        }
      };
      // le tracé n'existe que derrière le trait : il s'écrit à mesure
      c.save();
      c.beginPath();
      c.rect(0, 0, at < 0 ? width : Math.min(1, at) * width, height);
      c.clip();
      c.lineWidth = 1;
      c.strokeStyle = token("--encre");
      c.globalAlpha = 0.6;
      path();
      c.stroke();
      const cut = uniforms.cut;
      if (cut !== null && cut < hi) {
        c.beginPath();
        c.rect(0, 0, width, yOf(Math.max(cut, lo)));
        c.clip();
        c.globalAlpha = 1;
        c.lineWidth = 1.3;
        c.strokeStyle = token("--signal");
        path();
        c.stroke();
      }
      c.restore();
    };

    const draw = () => {
      const at = uniforms.sweep;
      if (line.current) {
        line.current.style.left = `${Math.max(0, Math.min(1, at)) * 100}%`;
        line.current.style.opacity = at < 0 || at > 1 ? "0" : "1";
      }
      // une zone apparaît quand le trait l'a dépassée
      board.current?.querySelectorAll<HTMLElement>("[data-x]").forEach((node) => {
        node.classList.toggle("vu", at < 0 || at >= Number(node.dataset.x));
      });
      drawTrace(at);
      if (!layer) return;
      const { width, height } = element.getBoundingClientRect();
      layer.resize(width, height, window.devicePixelRatio || 1);
      layer.draw(
        [
          [0, 0],
          [width, 0],
          [0, height],
          [width, height],
        ],
        width,
        height,
        uniforms,
      );
    };

    // Le trait traverse la pièce, s'arrête, puis recommence.
    const pass = reducedMotion()
      ? null
      : gsap.fromTo(
          uniforms,
          { sweep: 0 },
          { sweep: 1.3, duration: 8, ease: "none", repeat: -1, repeatDelay: 4, delay: 1.6, onUpdate: draw },
        );
    if (!pass) uniforms.sweep = -1;

    // Survol : c'est la souris qui balaye.
    const strip = element.parentElement!;
    const onMove = (event: PointerEvent) => {
      pass?.pause();
      const box = strip.getBoundingClientRect();
      uniforms.sweep = (event.clientX - box.left) / box.width;
      draw();
    };
    const onLeave = () => pass?.restart(true);
    if (pass) {
      strip.addEventListener("pointermove", onMove);
      strip.addEventListener("pointerleave", onLeave);
    }

    if (done) {
      Promise.all([fetchHeat(scan.id), fetchZones(scan.id, 0.01)])
        .then(([loaded, result]) => {
          if (!alive) return;
          const heat = { ...loaded, values: normalize(loaded.values) };
          const ordered = sortedPart(heat.values);
          peaks = columnPeaks(heat);
          layer = new HeatLayer(element);
          layer.setColors(tokenRgb("--signal"), tokenRgb("--signal-fonce"), tokenRgb("--revelateur"));
          layer.setHeat(heat);
          uniforms.cut = cutFor(ordered, 0.01).cut;
          uniforms.top = ordered.length ? ordered[0] : 1;
          uniforms.floor = ordered.length ? ordered[ordered.length - 1] : 0;
          // les plus suspectes, rangées de gauche à droite pour que les filets ne se croisent pas
          setZones(
            result.zones.slice(0, PRINTS).sort((a, b) => a.view[0] + a.view[2] - (b.view[0] + b.view[2])),
          );
          draw();
        })
        .catch(() => undefined); // sans carte, la pièce s'affiche simplement nue
    }
    window.addEventListener("resize", draw);
    return () => {
      alive = false;
      pass?.kill();
      strip.removeEventListener("pointermove", onMove);
      strip.removeEventListener("pointerleave", onLeave);
      window.removeEventListener("resize", draw);
      layer?.clear();
    };
  }, [scan?.id, done]);

  // Sans animation, tout est montré d'emblée.
  useEffect(() => {
    if (reducedMotion()) board.current?.querySelectorAll("[data-x]").forEach((node) => node.classList.add("vu"));
  }, [zones]);

  if (!scan) return null;
  const info = { width: long, height: short } as ImageInfo;
  const open = () => image.current && onOpen(scan, image.current);
  const centre = (zone: Zone) => (zone.view[0] + zone.view[2]) / 2 / long;

  return (
    <div className="vitrine" ref={board}>
      <button type="button" className="vitrine__piece" style={{ aspectRatio: `${long} / ${short}` }} onClick={open} aria-label={`Ouvrir ${scan.name}`}>
        <img ref={image} src={overviewUrl(scan.id)} alt="" decoding="async" />
        <canvas ref={canvas} aria-hidden="true" />
        {zones.map((zone) => (
          <span
            key={zone.rank}
            className="vitrine__point"
            data-x={centre(zone)}
            style={{ left: `${centre(zone) * 100}%`, top: `${((zone.view[1] + zone.view[3]) / 2 / short) * 100}%` }}
            aria-hidden="true"
          />
        ))}
        <span className="vitrine__trait" ref={line} aria-hidden="true" />
      </button>
      <canvas className="vitrine__trace" ref={trace} aria-hidden="true" />
      {zones.length > 0 && (
        <>
          <svg className="vitrine__filets" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">
            {zones.map((zone, k) => {
              const from = centre(zone) * 1000;
              const to = ((k + 0.5) / zones.length) * 1000;
              return <path key={zone.rank} data-x={centre(zone)} d={`M${from} 0 V34 L${to} 66 V100`} />;
            })}
          </svg>
          <ol className="vitrine__tirages" style={{ gridTemplateColumns: `repeat(${zones.length}, 1fr)` }}>
            {zones.map((zone) => (
              <li key={zone.rank} data-x={centre(zone)}>
                <button type="button" onClick={open} aria-label={`Zone ${zone.rank} de ${scan.name}`}>
                  <img src={cropUrl(scan.id, zone.view, info, 320)} alt="" loading="lazy" decoding="async" />
                  <span>{zone.rank}</span>
                </button>
              </li>
            ))}
          </ol>
        </>
      )}
      <p className="vitrine__legende">
        <span>{scan.name}</span>
        <span>{done ? "Survolez la pièce pour la balayer" : "Pas encore contrôlée"}</span>
        <button type="button" onClick={open}>
          Ouvrir cette pièce <span aria-hidden="true">→</span>
        </button>
      </p>
    </div>
  );
}
