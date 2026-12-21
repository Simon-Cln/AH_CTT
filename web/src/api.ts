// Appels au serveur local d'inspection. Tout reste sur 127.0.0.1.

export type ScanStatus = "nouveau" | "en_cours" | "analyse";

export type Scan = {
  id: string;
  panel_id: string;
  name: string;
  width: number;
  height: number;
  status: ScanStatus;
  seen_in_training: boolean;
  annotated: number; // formes tracées par l'annotateur sur ce scan
};

/** Une forme tracée par l'annotateur, dans le repère d'affichage. Le type de défaut n'est pas transmis. */
export type Shape = { id: string; kind: "rectangle" | "polygon" | "linestrip"; points: [number, number][]; view: Box };

export type ImageInfo = {
  width: number; // repère d'affichage : la pièce est couchée
  height: number;
  scan_width: number;
  scan_height: number;
  rotated: boolean;
  tile_size: number;
  max_level: number;
  min_level: number;
};

export type Box = [number, number, number, number]; // x0, y0, x1, y1

export type Zone = {
  rank: number;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  area_px: number;
  n_cells: number;
  score: number;
  mean_score: number;
  view: Box; // la même zone dans le repère d'affichage
};

export type Result = {
  share_requested: number;
  share_flagged: number;
  threshold: number | null;
  everything: boolean;
  flagged_cells: number;
  part_cells: number;
  n_zones: number;
  n_zones_dropped: number;
  dropped_cells: number;
  zones: Zone[];
  warnings: string[];
  reading: string[];
};

export type AnalysisEvent =
  | { type: "prepare" }
  | { type: "start"; rows: number; cols: number; cell: number; cells: number; total: number }
  | { type: "batch"; done: number; total: number; tiles: [number, number, number, number][]; data: string }
  | { type: "done" }
  | { type: "error"; message: string };

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (cause) {
    if ((cause as Error).name === "AbortError") throw cause;
    throw new ApiError(0, "Le serveur d'inspection ne répond pas. Relancez « defects-web ».");
  }
  if (!response.ok) {
    let detail = `Erreur ${response.status}`;
    try {
      detail = (await response.json()).detail ?? detail;
    } catch {
      // corps illisible : on garde le code
    }
    throw new ApiError(response.status, String(detail));
  }
  return response;
}

export async function listScans(): Promise<{ scans: Scan[]; model: { name: string } | null }> {
  return (await request("/api/scans")).json();
}

export async function imageInfo(id: string): Promise<ImageInfo> {
  return (await request(`/api/scans/${id}/image`)).json();
}

export function tileUrl(id: string, level: number, x: number, y: number): string {
  return `/api/scans/${id}/tiles/${level}/${x}_${y}.jpg`;
}

export function overviewUrl(id: string): string {
  return `/api/scans/${id}/overview.jpg`;
}

/** Extrait de la surface autour d'une boîte du repère d'affichage, pour la planche contact. */
export function cropUrl(id: string, box: Box, info: ImageInfo, side = 240): string {
  const w = box[2] - box[0];
  const h = box[3] - box[1];
  const half = Math.max(w, h, 420) * 0.7; // un carré, avec de la marge : on voit où est la zone
  const cx = (box[0] + box[2]) / 2;
  const cy = (box[1] + box[3]) / 2;
  const x0 = Math.max(0, Math.round(cx - half));
  const y0 = Math.max(0, Math.round(cy - half));
  const x1 = Math.min(info.width, Math.round(cx + half));
  const y1 = Math.min(info.height, Math.round(cy + half));
  return `/api/scans/${id}/crop.jpg?x0=${x0}&y0=${y0}&x1=${x1}&y1=${y1}&side=${side}`;
}

export async function fetchAnnotations(id: string): Promise<Shape[]> {
  return (await (await request(`/api/scans/${id}/annotations`)).json()).shapes;
}

export async function startAnalysis(id: string): Promise<ScanStatus> {
  return (await (await request(`/api/scans/${id}/analysis`, { method: "POST" })).json()).status;
}

export async function fetchHeat(
  id: string,
): Promise<{ rows: number; cols: number; cell: number; values: Float32Array }> {
  const response = await request(`/api/scans/${id}/heat`);
  const values = new Float32Array(await response.arrayBuffer());
  return {
    rows: Number(response.headers.get("x-rows")),
    cols: Number(response.headers.get("x-cols")),
    cell: Number(response.headers.get("x-cell")),
    values,
  };
}

export async function fetchZones(id: string, share: number, signal?: AbortSignal): Promise<Result> {
  return (await request(`/api/scans/${id}/zones?share=${share}`, { signal })).json();
}

/** Flux d'avancement d'une analyse. Renvoie la fonction qui le ferme. */
export function openEvents(id: string, onEvent: (event: AnalysisEvent) => void): () => void {
  const source = new EventSource(`/api/scans/${id}/analysis/events`);
  source.onmessage = (message) => {
    const event = JSON.parse(message.data) as AnalysisEvent;
    onEvent(event);
    if (event.type === "done" || event.type === "error") source.close();
  };
  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) return;
    source.close();
    onEvent({ type: "error", message: "La liaison avec le serveur s'est interrompue pendant l'analyse." });
  };
  return () => source.close();
}

/** Valeurs d'un lot de tuiles (float32, petit-boutiste) envoyées en base 64. */
export function decodeValues(data: string): Float32Array {
  const binary = atob(data);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  return new Float32Array(bytes.buffer);
}
