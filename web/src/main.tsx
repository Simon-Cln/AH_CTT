// Trois écritures, toutes embarquées : le pochoir des marquages de tôle, et B612, la police
// dessinée pour les écrans de cockpit d'Airbus, en version texte et en version à chasse fixe.
import "@fontsource-variable/big-shoulders-stencil/wght.css";
import "@fontsource/b612/400.css";
import "@fontsource/b612/700.css";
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
