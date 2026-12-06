import React from "react";

interface PitchMapProps {
  registered: string;
  playable?: Record<string, number>;
}

// Normalized coordinates (x: 0 left .. 100 right attack, y: 0 top .. 100 bottom)
const POS_COORDS: Record<string, [number, number]> = {
  GK: [10, 50],
  CWP: [21, 50],
  CB: [25, 50],
  CBT: [25, 50],
  LB: [29, 18],
  RB: [29, 82],
  SB: [29, 20],
  DMF: [42, 50],
  DM: [42, 50],
  WB: [47, 18],
  CMF: [54, 50],
  CM: [54, 50],
  LMF: [56, 17],
  RMF: [56, 83],
  SM: [56, 20],
  AMF: [69, 50],
  AM: [69, 50],
  LWF: [77, 18],
  RWF: [77, 82],
  WG: [77, 20],
  SS: [80, 50],
  CF: [89, 50],
};

export const PitchMap: React.FC<PitchMapProps> = ({ registered, playable = {} }) => {
  const regPos = POS_COORDS[registered] ?? [50, 50];

  return (
    <div
      className="relative rounded-lg border p-1.5"
      style={{
        backgroundColor: "color-mix(in srgb, var(--pf-green) 8%, var(--pf-panel2))",
        borderColor: "var(--pf-line)",
      }}
      title={`Registered: ${registered}`}
    >
      <svg width={132} height={84} viewBox="0 0 100 64" className="block">
        {/* Pitch markings */}
        <rect
          x={2}
          y={2}
          width={96}
          height={60}
          rx={3}
          fill="none"
          stroke="var(--pf-line_strong)"
          strokeWidth={1}
        />
        <line x1={50} y1={2} x2={50} y2={62} stroke="var(--pf-line_strong)" strokeWidth={0.8} />
        <circle cx={50} cy={32} r={8.5} fill="none" stroke="var(--pf-line_strong)" strokeWidth={0.8} />
        <rect x={2} y={16} width={13} height={32} fill="none" stroke="var(--pf-line_strong)" strokeWidth={0.8} />
        <rect x={85} y={16} width={13} height={32} fill="none" stroke="var(--pf-line_strong)" strokeWidth={0.8} />

        {/* Secondary playable markers */}
        {Object.entries(playable).map(([pos, level]) => {
          if (!level || pos === registered) return null;
          const pt = POS_COORDS[pos];
          if (!pt) return null;
          const y = (pt[1] / 100) * 60 + 2;
          const x = (pt[0] / 100) * 96 + 2;
          return (
            <circle
              key={pos}
              cx={x}
              cy={y}
              r={level === 2 ? 3.2 : 2.3}
              fill={level === 2 ? "var(--pf-green)" : "var(--pf-dim)"}
              opacity={level === 2 ? 0.85 : 0.45}
            >
              <title>{`${pos}: ${level === 2 ? "Natural" : "Can play"}`}</title>
            </circle>
          );
        })}

        {/* Registered primary position */}
        {(() => {
          const x = (regPos[0] / 100) * 96 + 2;
          const y = (regPos[1] / 100) * 60 + 2;
          return (
            <g>
              <circle
                cx={x}
                cy={y}
                r={5.8}
                fill="var(--pf-accent)"
                stroke="var(--pf-bg)"
                strokeWidth={1.2}
              />
              <text
                x={x}
                y={y + 0.3}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={4.8}
                fontWeight={800}
                fill="var(--pf-ink)"
              >
                {registered}
              </text>
            </g>
          );
        })()}
      </svg>
    </div>
  );
};
