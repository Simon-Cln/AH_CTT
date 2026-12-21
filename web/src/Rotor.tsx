// Le rotor : le motif du site. Un disque, un moyeu, des pales fines. Il sert de marque, de
// témoin de travail quand le détecteur tourne, et de figure d'ouverture.

import { forwardRef } from "react";

type Props = { blades?: number; detail?: boolean; className?: string };

export const Rotor = forwardRef<SVGGElement, Props>(function Rotor({ blades = 4, detail = false, className }, ref) {
  return (
    <svg className={`rotor${className ? ` ${className}` : ""}`} viewBox="-100 -100 200 200" aria-hidden="true">
      <circle r="98" className="rotor__trait" />
      {detail && (
        <>
          <circle r="66" className="rotor__trait rotor__trait--leger" />
          <circle r="33" className="rotor__trait rotor__trait--leger" />
          {Array.from({ length: 72 }, (_, k) => (
            <line
              key={k}
              className="rotor__trait"
              x1="0"
              y1={k % 6 === 0 ? -91 : -95}
              x2="0"
              y2="-98"
              transform={`rotate(${k * 5})`}
            />
          ))}
        </>
      )}
      <g ref={ref} className="rotor__pales">
        {Array.from({ length: blades }, (_, k) => (
          <path key={k} d="M-1.9 -9 L-1 -96 L1 -96 L1.9 -9 Z" transform={`rotate(${(k * 360) / blades})`} />
        ))}
      </g>
      <circle r="6.5" className="rotor__moyeu" />
    </svg>
  );
});
