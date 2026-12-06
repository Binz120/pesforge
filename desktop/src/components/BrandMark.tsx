import React, { useId } from "react";

interface BrandMarkProps {
  size?: number;
  className?: string;
}

/**
 * Geometric hexagonal tactical crest mark matching assets/pesforge-logo.svg,
 * reactive to active CSS theme tokens (--pf-accent, --pf-fg, --pf-panel).
 */
export const BrandMark: React.FC<BrandMarkProps> = ({ size = 28, className = "" }) => {
  const uid = useId().replace(/:/g, "");
  const gPlate = `pf-plate-${uid}`;
  const gGold = `pf-gold-${uid}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 512 512"
      fill="none"
      className={`shrink-0 ${className}`}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={gPlate} x1="56" y1="40" x2="456" y2="472" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="var(--pf-panel2)" />
          <stop offset="100%" stopColor="var(--pf-bg)" />
        </linearGradient>
        <linearGradient id={gGold} x1="150" y1="110" x2="362" y2="402" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="var(--pf-accent_hi)" />
          <stop offset="55%" stopColor="var(--pf-accent)" />
          <stop offset="100%" stopColor="var(--pf-accent_lo)" />
        </linearGradient>
      </defs>

      <rect x="24" y="24" width="464" height="464" rx="112" fill={`url(#${gPlate})`} />
      <rect
        x="29"
        y="29"
        width="454"
        height="454"
        rx="107"
        stroke="var(--pf-accent)"
        strokeOpacity="0.45"
        strokeWidth="12"
      />

      <polygon
        points="256.00,78.00 410.15,167.00 410.15,345.00 256.00,434.00 101.85,345.00 101.85,167.00"
        stroke="var(--pf-accent)"
        strokeOpacity="0.34"
        strokeWidth="10"
        strokeLinejoin="round"
      />

      <polygon
        points="247,114 138,177 138,335 247,398 247,348 182,310.5 182,201.5 247,164"
        fill="var(--pf-fg)"
      />
      <polygon
        points="265,114 374,177 374,262.1 330,287.5 330,201.5 265,164"
        fill={`url(#${gGold})`}
      />
      <polygon
        points="374,285.1 374,335 265,398 265,348"
        fill={`url(#${gGold})`}
        fillOpacity="0.72"
      />

      <polygon
        points="256.00,210.00 295.84,233.00 295.84,279.00 256.00,302.00 216.16,279.00 216.16,233.00"
        fill={`url(#${gGold})`}
      />
      <polygon
        points="256.00,235.00 274.19,245.50 274.19,266.50 256.00,277.00 237.81,266.50 237.81,245.50"
        fill="var(--pf-bg)"
      />
    </svg>
  );
};

interface BrandLockupProps {
  markSize?: number;
  titleSize?: "sm" | "lg";
  subtitle?: string;
}

export const BrandLockup: React.FC<BrandLockupProps> = ({
  markSize = 28,
  titleSize = "sm",
  subtitle,
}) => (
  <div className="flex items-center gap-2.5 shrink-0">
    <BrandMark size={markSize} className="drop-shadow-sm" />
    <div className="flex flex-col leading-none">
      <div className="flex items-center gap-1.5">
        <span
          className={`font-display font-bold tracking-tight ${
            titleSize === "lg" ? "text-xl" : "text-[15px]"
          }`}
          style={{ color: "var(--pf-fg)" }}
        >
          PES<span style={{ color: "var(--pf-accent_text)" }}>FORGE</span>
        </span>
        {titleSize === "sm" && (
          <span
            className="rounded px-1.5 py-[2px] text-[9px] font-bold uppercase tracking-widest border"
            style={{
              backgroundColor: "color-mix(in srgb, var(--pf-accent) 12%, transparent)",
              borderColor: "color-mix(in srgb, var(--pf-accent) 32%, transparent)",
              color: "var(--pf-accent_text)",
            }}
          >
            Studio
          </span>
        )}
      </div>
      {subtitle && (
        <span className="text-[11px] mt-1 font-medium" style={{ color: "var(--pf-dim)" }}>
          {subtitle}
        </span>
      )}
    </div>
  </div>
);
