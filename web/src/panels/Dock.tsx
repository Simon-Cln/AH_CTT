// Barre d'outils : des pictogrammes ronds, rien d'écrit. Le nom et la touche n'apparaissent
// qu'au survol ou au clavier.

import type { ReactNode } from "react";

export type ToolSpec = {
  id: string;
  label: string;
  keyName: string;
  on: boolean;
  detail?: string;
  onToggle(): void;
};

const stroke = { fill: "none", stroke: "currentColor", strokeWidth: 1.4, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

const ICONS: Record<string, ReactNode> = {
  marks: (
    <>
      <circle cx="12" cy="12" r="7.5" {...stroke} />
      <circle cx="12" cy="12" r="2.4" fill="currentColor" />
    </>
  ),
  developer: <path d="M12 4c3.2 4.2 5.2 6.8 5.2 9.4a5.2 5.2 0 0 1-10.4 0C6.8 10.800 8.800 8.200 12 4z" {...stroke} />,
  compare: (
    <>
      <circle cx="9" cy="12" r="5.5" {...stroke} />
      <circle cx="15" cy="12" r="5.5" {...stroke} />
    </>
  ),
  lamp: (
    <>
      <circle cx="12" cy="12" r="3" {...stroke} />
      <path d="M12 3.500v2.500M12 18v2.500M3.500 12h2.500M18 12h2.500M6 6l1.800 1.800M16.200 16.200 18 18M18 6l-1.800 1.800M7.800 16.200 6 18" {...stroke} />
    </>
  ),
  gauge: <path d="M5.500 17.500 18.500 6.500M3.800 14.800l3.400 5.400M16.800 3.800l3.400 5.400" {...stroke} />,
  tour: (
    <>
      <circle cx="12" cy="12" r="1.600" fill="currentColor" />
      <path d="M12 12V3.500M12 12l7.400 4.200M12 12l-7.400 4.200" {...stroke} />
    </>
  ),
  sound: <path d="M7 10v4M12 5.500v13M17 8.500v7" {...stroke} />,
  help: <path d="M9.200 9.400a2.900 2.900 0 1 1 4.300 2.500c-.900.600-1.500 1.100-1.500 2.300M12 17.300v.200" {...stroke} />,
};

export function Dock({ tools }: { tools: ToolSpec[] }) {
  return (
    <div className="barre" role="toolbar" aria-label="Outils">
      {tools.map((tool) => (
        <button
          key={tool.id}
          type="button"
          className={`barre__outil${tool.on ? " barre__outil--actif" : ""}`}
          aria-pressed={tool.on}
          aria-label={tool.label}
          onClick={tool.onToggle}
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            {ICONS[tool.id]}
          </svg>
          <span className="barre__bulle" aria-hidden="true">
            {tool.label}
            {tool.detail && <em> · {tool.detail}</em>}
            <kbd>{tool.keyName}</kbd>
          </span>
        </button>
      ))}
    </div>
  );
}
