// Zones signalées, entourées au crayon gras par-dessus la pièce, comme le fait un contrôleur.
// Leur tracé, leur croissance et leur fusion sont animés : on voit d'où vient chaque zone.

import gsap from "gsap";
import type { Box, Zone } from "../api";
import { matchZones } from "../geometry";
import { ARRIVE, QUICK, STATE, seconds } from "../motion";

type Item = {
  zone: Zone;
  box: Box; // boîte dessinée en ce moment (repère d'affichage)
  appear: number; // part du contour déjà tracée
  alpha: number;
  pulse: number;
};

export type Project = (x: number, y: number) => [number, number];

const LABELLED = 40; // au-delà, les numéros ne s'affichent que de près

export class ZoneLayer {
  private context: CanvasRenderingContext2D;
  private items: Item[] = [];
  private leaving: Item[] = [];
  private selected: number | null = null;
  private accent = "#d4002a";
  private ink = "#ffffff";

  constructor(
    private canvas: HTMLCanvasElement,
    private invalidate: () => void,
  ) {
    this.context = canvas.getContext("2d")!;
  }

  setColors(accent: string, ink: string): void {
    this.accent = accent;
    this.ink = ink;
  }

  /**
   * Remplace les zones. `gather` : fin d'analyse, les cadres se tracent dans l'ordre des rangs.
   * `update` : changement de réglage, chaque cadre naît de celui qu'il prolonge.
   */
  setZones(zones: Zone[], mode: "gather" | "update" | "instant"): void {
    const previous = this.items;
    gsap.killTweensOf(previous);
    const origin = mode === "update" ? matchZones(previous.map((p) => p.zone), zones) : [];
    const kept = new Set<number>();
    this.items = zones.map((zone, k) => {
      const from = mode === "update" && origin[k] >= 0 ? previous[origin[k]] : null;
      if (from) kept.add(origin[k]);
      const [x0, y0, x1, y1] = zone.view;
      const centre: Box = [(x0 + x1) / 2, (y0 + y1) / 2, (x0 + x1) / 2, (y0 + y1) / 2];
      const item: Item = {
        zone,
        box: mode === "instant" ? [...zone.view] : from ? [...from.box] : mode === "update" ? centre : [...zone.view],
        appear: mode === "gather" ? 0 : 1,
        alpha: mode === "update" && !from ? 0 : 1,
        pulse: 0,
      };
      if (mode === "gather") {
        gsap.to(item, {
          appear: 1,
          duration: seconds(0.9),
          delay: seconds(Math.min(k * 0.022, 1.3)),
          ease: ARRIVE,
          onUpdate: this.invalidate,
        });
      } else if (mode === "update") {
        gsap.to(item.box, {
          0: x0,
          1: y0,
          2: x1,
          3: y1,
          duration: seconds(0.32),
          ease: ARRIVE,
          onUpdate: this.invalidate,
        });
        gsap.to(item, { alpha: 1, duration: seconds(QUICK), onUpdate: this.invalidate });
      }
      return item;
    });
    // Les zones qui disparaissent s'effacent sur place.
    gsap.killTweensOf(this.leaving);
    this.leaving = mode === "update" ? previous.filter((_, k) => !kept.has(k)) : [];
    for (const item of this.leaving) {
      gsap.to(item, {
        alpha: 0,
        duration: seconds(QUICK),
        onUpdate: this.invalidate,
        onComplete: () => {
          this.leaving = this.leaving.filter((other) => other !== item);
        },
      });
    }
    if (seconds(1) === 0) this.leaving = [];
    this.invalidate();
  }

  select(rank: number | null): void {
    this.selected = rank;
    this.invalidate();
  }

  /** Un battement, pour relier une ligne de la liste à son cadre. */
  pulse(rank: number): void {
    const item = this.items.find((i) => i.zone.rank === rank);
    if (!item || seconds(1) === 0) return;
    gsap.fromTo(item, { pulse: 1 }, { pulse: 0, duration: STATE, ease: ARRIVE, onUpdate: this.invalidate });
  }

  resize(width: number, height: number, ratio: number): void {
    const w = Math.round(width * ratio);
    const h = Math.round(height * ratio);
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.context.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  /** Un cercle tracé à la main : il ondule un peu et ses deux bouts ne se rejoignent pas. */
  private ring(cx: number, cy: number, rx: number, ry: number, seed: number, appear: number): void {
    const c = this.context;
    const steps = 64;
    const turns = 1.07;
    const n = Math.max(2, Math.round(steps * turns * appear));
    c.beginPath();
    for (let k = 0; k <= n; k++) {
      const u = k / steps;
      const a = -2.3 + seed + u * Math.PI * 2;
      const wobble = 1 + 0.03 * Math.sin(3 * a + seed * 7) + 0.018 * Math.sin(5 * a + seed * 13) + 0.07 * (u / turns - 0.5);
      const x = cx + rx * wobble * Math.cos(a);
      const y = cy + ry * wobble * Math.sin(a);
      if (k === 0) c.moveTo(x, y);
      else c.lineTo(x, y);
    }
    c.stroke();
  }

  draw(project: Project, width: number, height: number, marks: number): void {
    const c = this.context;
    c.clearRect(0, 0, width, height);
    if (marks <= 0.01) return;
    c.font = '700 14px "Big Shoulders Stencil Variable", sans-serif';
    c.textBaseline = "middle";
    c.lineCap = "round";
    c.lineJoin = "round";
    const labels: [number, number, number, number][] = []; // numéros déjà posés : pas de chevauchement
    for (const item of [...this.leaving, ...this.items]) {
      if (item.alpha <= 0.01 || item.appear <= 0.001) continue;
      const [ax, ay] = project(item.box[0], item.box[1]);
      const [bx, by] = project(item.box[2], item.box[3]);
      const w = Math.abs(bx - ax);
      const h = Math.abs(by - ay);
      const cx = (ax + bx) / 2;
      const cy = (ay + by) / 2;
      if (cx - w > width || cy - h > height || cx + w < 0 || cy + h < 0) continue;
      const chosen = item.zone.rank === this.selected;
      const seed = (item.zone.rank * 2.399) % 6.283;
      c.globalAlpha = item.alpha * marks * (1 - item.pulse * 0.4);
      c.strokeStyle = this.accent;
      c.fillStyle = this.accent;
      const far = w < 12 && h < 12 && !chosen;
      let rx: number;
      let ry: number;
      if (far) {
        // vue de loin : un point, comme une touche de crayon
        rx = ry = 2.6 + item.pulse * 6;
        c.beginPath();
        c.arc(cx, cy, rx * Math.min(1, item.appear * 2), 0, Math.PI * 2);
        c.fill();
      } else {
        rx = Math.max(11, w * 0.72 + 7) + item.pulse * 10;
        ry = Math.max(11, h * 0.72 + 7) + item.pulse * 10;
        c.lineWidth = chosen ? 3.2 : 1.7;
        this.ring(cx, cy, rx, ry, seed, item.appear);
        // second passage, plus léger : la matière du crayon gras
        c.globalAlpha *= 0.35;
        c.lineWidth = chosen ? 1.6 : 1;
        this.ring(cx + 0.9, cy - 0.7, rx * 1.012, ry * 0.99, seed + 0.2, item.appear);
        c.globalAlpha = item.alpha * marks * (1 - item.pulse * 0.4);
      }
      const near = w > 30 && h > 16;
      if (item.appear > 0.6 && (chosen || item.zone.rank <= LABELLED || near)) {
        const text = String(item.zone.rank);
        const tw = c.measureText(text).width + 9;
        const lx = cx - rx * 0.72 - tw;
        const ly = cy - ry * 0.72 - 17;
        // Les zones arrivent dans l'ordre des rangs : en cas de chevauchement, le rang le plus
        // suspect garde son numéro. La zone choisie l'affiche toujours.
        const free = labels.every(([ax0, ay0, ax1, ay1]) => lx > ax1 || lx + tw < ax0 || ly > ay1 || ly + 17 < ay0);
        if (chosen || free) {
          labels.push([lx - 2, ly - 2, lx + tw + 2, ly + 19]);
          c.globalAlpha *= Math.min(1, (item.appear - 0.6) / 0.4);
          c.fillStyle = this.accent;
          c.fillRect(lx, ly, tw, 17);
          c.fillStyle = this.ink;
          c.fillText(text, lx + 4.5, ly + 9.5);
        }
      }
    }
    c.globalAlpha = 1;
  }
}
