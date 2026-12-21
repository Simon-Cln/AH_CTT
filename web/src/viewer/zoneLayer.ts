// Zones signalées, entourées au crayon gras par-dessus la pièce, comme le fait un contrôleur.
// Leur tracé, leur croissance et leur fusion sont animés : on voit d'où vient chaque zone.

import gsap from "gsap";
import type { Box, Shape, Zone } from "../api";
import { matchZones, thousands } from "../geometry";
import { ARRIVE, QUICK, STATE, seconds } from "../motion";

type Item = {
  zone: Zone;
  box: Box; // boîte dessinée en ce moment (repère d'affichage)
  appear: number; // part du contour déjà tracée
  alpha: number;
  pulse: number;
};

export type Project = (x: number, y: number) => [number, number];
/** Comparaison avec l'annotateur : rien, superposée, ou rideau (annotateur à gauche, détecteur à droite). */
export type Compare = "off" | "overlay" | "curtain";
type Point = [number, number];

const LABELLED = 40; // au-delà, les numéros ne s'affichent que de près

export class ZoneLayer {
  private context: CanvasRenderingContext2D;
  private items: Item[] = [];
  private leaving: Item[] = [];
  private selected: number | null = null;
  private accent = "#ff5a00";
  private shapes: Shape[] = [];
  private compare: Compare = "off";
  private split = 0;
  private gauge: { a: Point; b: Point } | null = null;
  private path: Point[] | null = null;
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

  /** Formes tracées par l'annotateur. */
  setShapes(shapes: Shape[]): void {
    this.shapes = shapes;
    this.invalidate();
  }

  setCompare(mode: Compare, split: number): void {
    this.compare = mode;
    this.split = split;
    this.invalidate();
  }

  /** Pied à coulisse : deux points de la pièce, ou rien. */
  setGauge(gauge: { a: Point; b: Point } | null): void {
    this.gauge = gauge;
    this.invalidate();
  }

  /** Chemin de la ronde d'inspection, de centre de zone en centre de zone. */
  setPath(path: Point[] | null): void {
    this.path = path;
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
    const curtain = this.compare === "curtain";
    if (this.path && this.path.length > 1 && marks > 0.01) {
      c.save();
      c.globalAlpha = 0.75 * marks;
      c.strokeStyle = "#f4f3ef";
      c.lineWidth = 1;
      c.setLineDash([3, 6]);
      c.beginPath();
      this.path.forEach(([x, y], k) => {
        const [px, py] = project(x, y);
        if (k === 0) c.moveTo(px, py);
        else c.lineTo(px, py);
      });
      c.stroke();
      c.restore();
    }
    if (marks > 0.01) {
      c.save();
      if (curtain) {
        c.beginPath();
        c.rect(this.split, 0, width - this.split, height);
        c.clip();
      }
      this.rings(project, width, height, marks);
      c.restore();
    }
    if (this.compare !== "off") {
      c.save();
      if (curtain) {
        c.beginPath();
        c.rect(0, 0, this.split, height);
        c.clip();
      }
      this.chalk(project, width, height);
      c.restore();
    }
    if (this.gauge) this.caliper(project);
  }

  /** Les marques de l'annotateur, à la craie : un trait clair sur une ombre d'encre. */
  private chalk(project: Project, width: number, height: number): void {
    const c = this.context;
    c.lineJoin = "round";
    c.lineCap = "round";
    c.setLineDash([]);
    for (const shape of this.shapes) {
      const points = shape.points.map(([x, y]) => project(x, y));
      const xs = points.map((p) => p[0]);
      const ys = points.map((p) => p[1]);
      const x0 = Math.min(...xs);
      const x1 = Math.max(...xs);
      const y0 = Math.min(...ys);
      const y1 = Math.max(...ys);
      if (x0 > width || y0 > height || x1 < 0 || y1 < 0) continue;
      c.beginPath();
      if (x1 - x0 < 7 && y1 - y0 < 7) {
        // vue de loin : un petit carré de craie, de taille constante
        c.rect((x0 + x1) / 2 - 3.5, (y0 + y1) / 2 - 3.5, 7, 7);
      } else {
        points.forEach(([x, y], k) => (k === 0 ? c.moveTo(x, y) : c.lineTo(x, y)));
        if (shape.kind !== "linestrip") c.closePath();
      }
      c.globalAlpha = 0.55;
      c.strokeStyle = "#121211";
      c.lineWidth = 4.5;
      c.stroke();
      c.globalAlpha = 1;
      c.strokeStyle = "#f4f3ef";
      c.lineWidth = 1.8;
      c.stroke();
    }
  }

  /** Pied à coulisse : une cote entre deux mâchoires, comme sur un plan. */
  private caliper(project: Project): void {
    const c = this.context;
    const { a, b } = this.gauge!;
    const [ax, ay] = project(a[0], a[1]);
    const [bx, by] = project(b[0], b[1]);
    const length = Math.hypot(bx - ax, by - ay);
    if (length < 2) return;
    const nx = -(by - ay) / length;
    const ny = (bx - ax) / length;
    const jaw = 13;
    const trace = () => {
      c.beginPath();
      c.moveTo(ax, ay);
      c.lineTo(bx, by);
      for (const [x, y] of [
        [ax, ay],
        [bx, by],
      ]) {
        c.moveTo(x - nx * jaw, y - ny * jaw);
        c.lineTo(x + nx * jaw, y + ny * jaw);
      }
    };
    c.save();
    c.setLineDash([]);
    c.lineCap = "butt";
    c.globalAlpha = 0.6;
    c.strokeStyle = "#121211";
    c.lineWidth = 4;
    trace();
    c.stroke();
    c.globalAlpha = 1;
    c.strokeStyle = "#f4f3ef";
    c.lineWidth = 1.4;
    trace();
    c.stroke();
    const text = `${thousands(Math.round(Math.hypot(b[0] - a[0], b[1] - a[1])))} px`;
    c.font = '400 11px "B612 Mono", monospace';
    c.textBaseline = "middle";
    const tw = c.measureText(text).width + 12;
    const mx = (ax + bx) / 2 + nx * 20 - tw / 2;
    const my = (ay + by) / 2 + ny * 20 - 9;
    c.fillStyle = "#f6f5f1";
    c.fillRect(mx, my, tw, 18);
    c.strokeStyle = "#121211";
    c.lineWidth = 1;
    c.strokeRect(mx + 0.5, my + 0.5, tw - 1, 17);
    c.fillStyle = "#121211";
    c.fillText(text, mx + 6, my + 9.5);
    c.restore();
  }

  private rings(project: Project, width: number, height: number, marks: number): void {
    const c = this.context;
    c.font = '700 11px "B612 Mono", monospace';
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
        const tw = c.measureText(text).width + 10;
        const lx = cx - rx * 0.72 - tw;
        const ly = cy - ry * 0.72 - 17;
        // Les zones arrivent dans l'ordre des rangs : en cas de chevauchement, le rang le plus
        // suspect garde son numéro. La zone choisie l'affiche toujours.
        const free = labels.every(([ax0, ay0, ax1, ay1]) => lx > ax1 || lx + tw < ax0 || ly > ay1 || ly + 17 < ay0);
        if (chosen || free) {
          labels.push([lx - 2, ly - 2, lx + tw + 2, ly + 19]);
          c.globalAlpha *= Math.min(1, (item.appear - 0.6) / 0.4);
          c.fillStyle = this.accent;
          c.beginPath();
          c.roundRect(lx, ly, tw, 17, 8.5);
          c.fill();
          c.fillStyle = this.ink;
          c.fillText(text, lx + 5, ly + 9);
        }
      }
    }
    c.globalAlpha = 1;
  }
}
