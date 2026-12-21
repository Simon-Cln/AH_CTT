// Durées et courbes, définies une fois. Chaque animation porte une information ; avec la
// préférence système « réduire les animations », toutes les durées tombent à zéro.

export function reducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Durée en secondes, nulle si les animations sont réduites. */
export function seconds(value: number): number {
  return reducedMotion() ? 0 : value;
}

// Relevé sur des sites primés (landonorris.com, obys.agency, rauno.me) : deux durées, 0,2 s et
// 0,6 s, et une sortie « exponentielle » très franche, cubic-bezier(0.19, 1, 0.22, 1).
export const QUICK = 0.2; // retour immédiat à un geste
export const STATE = 0.6; // changement d'état
export const ARRIVE = "expo.out"; // ce qui arrive : départ vif, pose longue, rien ne rebondit
export const TRAVEL = "expo.inOut";
