// Durées et courbes, définies une fois. Chaque animation porte une information ; avec la
// préférence système « réduire les animations », toutes les durées tombent à zéro.

export function reducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Durée en secondes, nulle si les animations sont réduites. */
export function seconds(value: number): number {
  return reducedMotion() ? 0 : value;
}

export const QUICK = 0.18; // retour immédiat à un geste
export const STATE = 0.45; // changement d'état
export const ARRIVE = "power2.out"; // ce qui arrive : sortie douce, rien ne rebondit
export const TRAVEL = "power2.inOut";
