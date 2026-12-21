// La pièce : zoom dans le scan avec OpenSeadragon, couche des réactions et cadres des zones
// par-dessus, déplacements continus de la caméra.

import gsap from "gsap";
import OpenSeadragon from "openseadragon";
import { type RefObject, useEffect, useRef } from "react";
import { type ImageInfo, type Shape, tileUrl } from "../api";
import { type Frame, flight, flightDuration } from "../geometry";
import { seconds } from "../motion";
import { HeatLayer, type HeatUniforms } from "./heatLayer";
import { LampLayer } from "./lampLayer";
import { type Compare, ZoneLayer } from "./zoneLayer";

export type Margins = { left: number; right: number; top: number; bottom: number };

export type ViewerHandle = {
  heat: HeatLayer;
  zones: ZoneLayer;
  /** Réglages de la couche des réactions ; à modifier puis `invalidate()`. */
  uniforms: HeatUniforms;
  invalidate(): void;
  /** Va à un cadrage par un déplacement continu. */
  fly(to: Frame): void;
  /** Revient à la pièce entière. */
  home(): void;
  /** Cadrage de la pièce entière. */
  whole(): Frame;
  /** Rectangle de la pièce à l'écran, en pixels de page (vue d'ensemble). */
  restingRect(): DOMRect;
  /** Allume ou éteint la lampe rasante. */
  lamp(on: boolean): void;
  /** Marques de l'annotateur et façon de les comparer aux taches. */
  shapes(shapes: Shape[]): void;
  compare(mode: Compare, split: number): void;
  /** Pied à coulisse : tirer sur la pièce mesure au lieu de la déplacer. */
  gauge(on: boolean): void;
  /** Chemin de la ronde d'inspection (points de la pièce), ou rien. */
  path(points: [number, number][] | null): void;
};

type Props = {
  /** Reçoit les commandes de la visionneuse tant qu'elle est affichée. */
  handle: RefObject<ViewerHandle | null>;
  scanId: string;
  info: ImageInfo;
  margins: Margins;
  onView(view: { x0: number; y0: number; x1: number; y1: number }): void;
  /** Point de la pièce sous le curseur (repère d'affichage), ou null hors de la pièce. */
  onPoint(point: { x: number; y: number } | null): void;
  onReady(): void;
  onFailure(message: string): void;
};

function tokenRgb(name: string): [number, number, number] {
  const hex = getComputedStyle(document.documentElement).getPropertyValue(name).trim().replace("#", "");
  return [0, 2, 4].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255) as [number, number, number];
}

export function Viewer({ handle, scanId, info, margins, onView, onPoint, onReady, onFailure }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const lampCanvas = useRef<HTMLCanvasElement>(null);
  const heatCanvas = useRef<HTMLCanvasElement>(null);
  const zoneCanvas = useRef<HTMLCanvasElement>(null);
  const callbacks = useRef({ onView, onPoint, onReady, onFailure });
  callbacks.current = { onView, onPoint, onReady, onFailure };

  useEffect(() => {
    const element = host.current!;
    let dirty = true;
    const invalidate = () => {
      dirty = true;
    };

    const viewer = OpenSeadragon({
      element,
      prefixUrl: "",
      drawer: "canvas", // un canevas ordinaire : la lampe rasante peut le relire
      showNavigationControl: false,
      tileSources: {
        width: info.width,
        height: info.height,
        tileSize: info.tile_size,
        minLevel: info.min_level,
        maxLevel: info.max_level,
        getTileUrl: (level: number, x: number, y: number) => tileUrl(scanId, level, x, y),
      } as unknown as OpenSeadragon.TileSourceOptions,
      viewportMargins: margins,
      animationTime: seconds(0.7),
      springStiffness: 9,
      zoomPerScroll: 1.32,
      minZoomImageRatio: 0.6,
      maxZoomPixelRatio: 4,
      visibilityRatio: 0.4,
      imageLoaderLimit: 8,
      immediateRender: true,
      gestureSettingsMouse: { clickToZoom: false, dblClickToZoom: true },
      keyboardNavEnabled: false,
    } as OpenSeadragon.Options);

    let heat: HeatLayer;
    let lamp: LampLayer;
    try {
      heat = new HeatLayer(heatCanvas.current!);
      lamp = new LampLayer(lampCanvas.current!);
    } catch (failure) {
      callbacks.current.onFailure((failure as Error).message);
      viewer.destroy();
      return;
    }
    heat.setColors(tokenRgb("--signal"), tokenRgb("--signal-fonce"), tokenRgb("--revelateur"));
    const zones = new ZoneLayer(zoneCanvas.current!, invalidate);
    zones.setColors(
      getComputedStyle(document.documentElement).getPropertyValue("--signal").trim(),
      getComputedStyle(document.documentElement).getPropertyValue("--encre").trim(),
    );
    const uniforms: HeatUniforms = { cut: null, top: 1, floor: 0, marks: 1, veil: 0, reveal: 1, sweep: -1, split: -1 };
    document.fonts.ready.then(invalidate); // les numéros de zone attendent leur police

    // Lampe rasante et point sous le curseur.
    const beam = { power: 0, x: -1000, y: -1000 };
    const onMove = (event: PointerEvent) => {
      const box = element.getBoundingClientRect();
      beam.x = event.clientX - box.left;
      beam.y = event.clientY - box.top;
      const p = viewer.viewport.viewerElementToImageCoordinates(new OpenSeadragon.Point(beam.x, beam.y));
      const inside = p.x >= 0 && p.y >= 0 && p.x <= info.width && p.y <= info.height;
      callbacks.current.onPoint(inside ? { x: p.x, y: p.y } : null);
      if (beam.power > 0) invalidate();
    };
    const onLeave = () => callbacks.current.onPoint(null);

    // Pied à coulisse : on tire d'un point à l'autre de la pièce.
    const rule = { on: false, pulling: false, a: [0, 0] as [number, number], b: [0, 0] as [number, number] };
    const imagePoint = (event: PointerEvent): [number, number] => {
      const box = element.getBoundingClientRect();
      const p = viewer.viewport.viewerElementToImageCoordinates(
        new OpenSeadragon.Point(event.clientX - box.left, event.clientY - box.top),
      );
      return [p.x, p.y];
    };
    const onDown = (event: PointerEvent) => {
      if (!rule.on || event.button !== 0) return;
      rule.pulling = true;
      rule.a = rule.b = imagePoint(event);
      zones.setGauge({ a: rule.a, b: rule.b });
    };
    const onPull = (event: PointerEvent) => {
      if (!rule.pulling) return;
      rule.b = imagePoint(event);
      zones.setGauge({ a: rule.a, b: rule.b });
    };
    const onUp = () => {
      rule.pulling = false;
    };
    element.addEventListener("pointerdown", onDown, true);
    element.addEventListener("pointermove", onPull);
    window.addEventListener("pointerup", onUp);
    element.addEventListener("pointermove", onMove);
    element.addEventListener("pointerleave", onLeave);

    const project = (x: number, y: number): [number, number] => {
      const p = viewer.viewport.imageToViewerElementCoordinates(new OpenSeadragon.Point(x, y));
      return [p.x, p.y];
    };

    const frameNow = (): Frame => {
      const bounds = viewer.viewport.viewportToImageRectangle(viewer.viewport.getBounds(true));
      return { cx: bounds.x + bounds.width / 2, cy: bounds.y + bounds.height / 2, w: bounds.width };
    };

    const apply = (frame: Frame) => {
      const size = viewer.viewport.getContainerSize();
      const h = (frame.w * size.y) / size.x;
      const rect = viewer.viewport.imageToViewportRectangle(
        frame.cx - frame.w / 2,
        frame.cy - h / 2,
        frame.w,
        h,
      );
      viewer.viewport.fitBounds(rect, true);
    };

    const whole = (): Frame => {
      const home = viewer.viewport.viewportToImageRectangle(viewer.viewport.getHomeBounds());
      return { cx: home.x + home.width / 2, cy: home.y + home.height / 2, w: home.width };
    };

    const journey = { t: 0 };
    const fly = (to: Frame) => {
      const from = frameNow();
      gsap.killTweensOf(journey);
      const duration = seconds(flightDuration(from, to));
      if (duration === 0) {
        apply(to);
        return;
      }
      journey.t = 0;
      gsap.to(journey, {
        t: 1,
        duration,
        ease: "none", // la courbe est dans la trajectoire elle-même
        onUpdate: () => apply(flight(from, to, journey.t)),
      });
    };

    // Une interaction directe interrompt un déplacement en cours.
    const interrupt = () => gsap.killTweensOf(journey);
    viewer.addHandler("canvas-drag", interrupt);
    viewer.addHandler("canvas-scroll", interrupt);
    viewer.addHandler("canvas-pinch", interrupt);

    handle.current = {
      heat,
      zones,
      uniforms,
      invalidate,
      fly,
      home: () => fly(whole()),
      whole,
      restingRect: () => {
        const box = element.getBoundingClientRect();
        const home = viewer.viewport.getHomeBounds();
        const a = viewer.viewport.viewportToViewerElementCoordinates(home.getTopLeft());
        const b = viewer.viewport.viewportToViewerElementCoordinates(home.getBottomRight());
        return new DOMRect(box.left + a.x, box.top + a.y, b.x - a.x, b.y - a.y);
      },
      shapes: (shapes) => zones.setShapes(shapes),
      compare: (mode, split) => {
        zones.setCompare(mode, split);
        uniforms.split = mode === "curtain" ? split : -1;
        invalidate();
      },
      path: (points) => zones.setPath(points),
      gauge: (on) => {
        rule.on = on;
        rule.pulling = false;
        viewer.setMouseNavEnabled(!on);
        if (!on) zones.setGauge(null);
      },
      lamp: (on) => {
        element.classList.toggle("visionneuse__piece--lampe", on);
        gsap.to(beam, { power: on ? 1 : 0, duration: seconds(0.6), ease: "expo.out", onUpdate: invalidate });
      },
    };

    viewer.addHandler("update-viewport", invalidate);
    viewer.addHandler("animation", invalidate);
    viewer.addHandler("resize", invalidate);
    viewer.addHandler("open", () => callbacks.current.onReady());
    viewer.addHandler("open-failed", () =>
      callbacks.current.onFailure("Ce scan ne peut pas être affiché : fichier illisible ou incomplet."),
    );

    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      if (!dirty || !viewer.isOpen()) return;
      dirty = false;
      const { width, height } = element.getBoundingClientRect();
      const ratio = window.devicePixelRatio || 1;
      heat.resize(width, height, ratio);
      zones.resize(width, height, ratio);
      lamp.resize(width, height, ratio);
      const scene = (viewer.drawer as unknown as { canvas: HTMLCanvasElement }).canvas;
      lamp.draw(scene, beam.x, beam.y, Math.min(width, height) * 0.34, beam.power, ratio);
      heat.draw(
        [project(0, 0), project(info.width, 0), project(0, info.height), project(info.width, info.height)],
        width,
        height,
        uniforms,
      );
      zones.draw(project, width, height, uniforms.marks);
      const bounds = viewer.viewport.viewportToImageRectangle(viewer.viewport.getBounds(true));
      callbacks.current.onView({
        x0: bounds.x,
        y0: bounds.y,
        x1: bounds.x + bounds.width,
        y1: bounds.y + bounds.height,
      });
    };
    raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      gsap.killTweensOf(journey);
      gsap.killTweensOf(beam);
      element.removeEventListener("pointermove", onMove);
      element.removeEventListener("pointerdown", onDown, true);
      element.removeEventListener("pointermove", onPull);
      window.removeEventListener("pointerup", onUp);
      element.removeEventListener("pointerleave", onLeave);
      heat.clear();
      viewer.destroy();
      handle.current = null;
    };
    // La visionneuse est recréée seulement quand on change de scan.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scanId]);

  return (
    <div className="visionneuse">
      <div ref={host} className="visionneuse__piece" />
      <canvas ref={lampCanvas} className="visionneuse__couche" aria-hidden="true" />
      <canvas ref={heatCanvas} className="visionneuse__couche" aria-hidden="true" />
      <canvas ref={zoneCanvas} className="visionneuse__couche" aria-hidden="true" />
    </div>
  );
}
