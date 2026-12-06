import React from "react";
import type { RadarPoint } from "../types";

interface StatRadarProps {
  points: RadarPoint[];
  ghostPoints?: RadarPoint[] | null;
  comparePoints?: RadarPoint[] | null;
  compareLabel?: string;
  primaryLabel?: string;
  size?: number;
}

export const StatRadar: React.FC<StatRadarProps> = ({
  points,
  ghostPoints = null,
  comparePoints = null,
  compareLabel,
  primaryLabel,
  size = 188,
}) => {
  if (!points || points.length !== 6) return null;

  const cx = size / 2;
  const cy = size / 2;
  const rMax = size * 0.34;
  const labelR = size * 0.445;

  const coord = (idx: number, val: number) => {
    const angle = (-Math.PI / 2) + (idx * Math.PI * 2) / 6;
    const norm = Math.max(0.08, Math.min(1, val / 99));
    return {
      x: cx + Math.cos(angle) * rMax * norm,
      y: cy + Math.sin(angle) * rMax * norm,
      lx: cx + Math.cos(angle) * labelR,
      ly: cy + Math.sin(angle) * labelR,
      ox: cx + Math.cos(angle) * rMax,
      oy: cy + Math.sin(angle) * rMax,
    };
  };

  const ringPoints = (val: number) =>
    points
      .map((_, i) => {
        const p = coord(i, val);
        return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
      })
      .join(" ");

  const polyPoints = (pts: RadarPoint[]) =>
    pts
      .map((pt, i) => {
        const p = coord(i, pt.value);
        return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
      })
      .join(" ");

  return (
    <div className="flex flex-col items-center">
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        className="overflow-visible select-none"
        aria-label="6-axis player attribute radar"
      >
        {[40, 60, 80, 99].map((ring) => (
          <polygon
            key={ring}
            points={ringPoints(ring)}
            fill="none"
            stroke="var(--pf-line)"
            strokeWidth={ring === 99 ? 1.25 : 0.85}
            strokeDasharray={ring === 99 ? undefined : "2 2"}
          />
        ))}

        {points.map((_, i) => {
          const p = coord(i, 99);
          return (
            <line
              key={i}
              x1={cx}
              y1={cy}
              x2={p.ox}
              y2={p.oy}
              stroke="var(--pf-line)"
              strokeWidth={0.85}
            />
          );
        })}

        {ghostPoints && ghostPoints.length === 6 && (
          <polygon
            points={polyPoints(ghostPoints)}
            fill="none"
            stroke="var(--pf-ghost)"
            strokeWidth={1.5}
            strokeDasharray="3 3"
          />
        )}

        {comparePoints && comparePoints.length === 6 && (
          <polygon
            points={polyPoints(comparePoints)}
            fill="color-mix(in srgb, var(--pf-magenta) 22%, transparent)"
            stroke="var(--pf-magenta)"
            strokeWidth={2}
            strokeLinejoin="round"
          />
        )}

        <polygon
          points={polyPoints(points)}
          fill="color-mix(in srgb, var(--pf-accent) 26%, transparent)"
          stroke="var(--pf-accent)"
          strokeWidth={2}
          strokeLinejoin="round"
        />

        {points.map((pt, i) => {
          const p = coord(i, pt.value);
          return (
            <g key={pt.axis}>
              <circle cx={p.x} cy={p.y} r={2.8} fill="var(--pf-accent)" />
              <text
                x={p.lx}
                y={p.ly - 3}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={10}
                fontWeight={700}
                fill="var(--pf-dim)"
              >
                {pt.axis}
              </text>
              <text
                x={p.lx}
                y={p.ly + 8}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={10}
                fontWeight={700}
                className="tabular-nums"
                fill="var(--pf-fg)"
              >
                {pt.value}
              </text>
            </g>
          );
        })}
      </svg>
      {(primaryLabel || compareLabel) && (
        <div className="mt-1 flex items-center gap-4 text-[11px]">
          {primaryLabel && (
            <span className="flex items-center gap-1.5 font-medium" style={{ color: "var(--pf-fg)" }}>
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: "var(--pf-accent)" }} />
              {primaryLabel}
            </span>
          )}
          {compareLabel && (
            <span className="flex items-center gap-1.5 font-medium" style={{ color: "var(--pf-fg)" }}>
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: "var(--pf-magenta)" }} />
              {compareLabel}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
