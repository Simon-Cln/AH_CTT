// Deux écritures, embarquées : Archivo, dont la largeur et la graisse varient (titres maigres et
// larges comme une immatriculation, texte en largeur normale), et B612 Mono, la chasse fixe
// dessinée pour les écrans de cockpit d'Airbus, pour tout ce qui se mesure.
import "@fontsource-variable/archivo/standard.css";
import "@fontsource/b612-mono/400.css";
import "@fontsource/b612-mono/700.css";
import "./styles/site.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";

createRoot(document.getElementById("racine")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
