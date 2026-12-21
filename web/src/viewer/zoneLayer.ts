// Cadres des zones signalées, tracés par-dessus la pièce. Leur apparition, leur croissance et
// leur fusion sont animées : on voit d'où vient chaque zone.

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
  private accent = "#d9480f";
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
          duration: seconds(0.55),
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

  draw(project: Project, width: number, height: number, marks: number): void {
    const c = this.context;
    c.clearRect(0, 0, width, height);
    if (marks <= 0.01) return;
    c.font = '500 11px "IBM Plex Mono", ui-monospace, monospace';
    c.textBaseline = "middle";
    const labels: [number, number, number, number][] = []; // numéros déjà posés : pas de chevauchement
    for (const item of [...this.leaving, ...this.items]) {
      if (item.alpha <= 0.01 || item.appear <= 0.001) continue;
      const [ax, ay] = project(item.box[0], item.box[1]);
      const [bx, by] = project(item.box[2], item.box[3]);
      let x = Math.min(ax, bx);
      let y = Math.min(ay, by);
      let w = Math.abs(bx - ax);
      let h = Math.abs(by - ay);
      if (x > width || y > height || x + w < 0 || y + h < 0) continue;
      const chosen = item.zone.rank === this.selected;
      if (w < 7 || h < 7) {
        // vue de loin : un repère de taille constante, pour que la zone reste visible
        const cx = x + w / 2;
        const cy = y + h / 2;
        w = Math.max(w, 7);
        h = Math.max(h, 7);
        x = cx - w / 2;
        y = cy - h / 2;
      }
      const pad = 3 + item.pulse * 10;
      x -= pad;
      y -= pad;
      w += 2 * pad;
      h += 2 * pad;
      const perimeter = 2 * (w + h);
      c.globalAlpha = item.alpha * marks * (1 - item.pulse * 0.5);
      c.strokeStyle = this.accent;
      c.lineWidth = chosen ? 2.5 : 1.25;
      c.setLineDash(item.appear < 1 ? [perimeter * item.appear, perimeter] : []);
      c.strokeRect(x, y, w, h);
      c.setLineDash([]);
      if (chosen) {
        // repères d'angle : la zone choisie se lit aussi de loin
        const t = 9;
        c.lineWidth = 2.5;
        c.beginPath();
        for (const [px, py, dx, dy] of [
          [x, y, -1, -1],
          [x + w, y, 1, -1],
          [x, y + h, -1, 1],
          [x + w, y + h, 1, 1],
        ]) {
          c.moveTo(px + dx * t, py);
          c.lineTo(px + dx * 3, py);
          c.moveTo(px, py + dy * t);
          c.lineTo(px, py + dy * 3);
        }
        c.stroke();
      }
      const near = w > 26 && h > 14;
      if (item.appear > 0.6 && (chosen || item.zone.rank <= LABELLED || near)) {
        const text = String(item.zone.rank);
        const tw = c.measureText(text).width + 8;
        const lx = x - c.lineWidth / 2;
        const ly = y - 15;
        // Les zones arrivent dans l'ordre des rangs : en cas de chevauchement, le rang le plus
        // suspect garde son numéro. La zone choisie l'affiche toujours.
        const free = labels.every(([ax0, ay0, ax1, ay1]) => lx > ax1 || lx + tw < ax0 || ly > ay1 || ly + 15 < ay0);
        if (chosen || free) {
          labels.push([lx - 2, ly - 2, lx + tw + 2, ly + 17]);
          c.globalAlpha *= Math.min(1, (item.appear - 0.6) / 0.4);
          c.fillStyle = this.accent;
          c.fillRect(lx, ly, tw, 15);
          c.fillStyle = this.ink;
          c.fillText(text, lx + 4, ly + 8);
        }
      }
    }
    c.globalAlpha = 1;
  }
}
