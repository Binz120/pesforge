import React, { useId } from "react";

interface BrandMarkProps {
  size?: number;
  className?: string;
}

/**
 * PESForge Studio anvil P+F monogram with soccer ball core,
 * matching assets/pesforge-logo.svg.
 */
export const BrandMark: React.FC<BrandMarkProps> = ({ size = 28, className = "" }) => {
  const uid = useId().replace(/:/g, "");
  const gPlate = `pf-plate-${uid}`;
  const gRim = `pf-rim-${uid}`;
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
          <stop offset="0%" stopColor="#131e27" />
          <stop offset="100%" stopColor="#090f15" />
        </linearGradient>
        <linearGradient id={gRim} x1="72" y1="48" x2="440" y2="464" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#e5c898" stopOpacity="0.78" />
          <stop offset="50%" stopColor="#ceac7c" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#7a613b" stopOpacity="0.65" />
        </linearGradient>
        <linearGradient id={gGold} x1="80" y1="120" x2="340" y2="380" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#dfc193" />
          <stop offset="55%" stopColor="#ceac7c" />
          <stop offset="100%" stopColor="#b5905d" />
        </linearGradient>
      </defs>

      <rect x="24" y="24" width="464" height="464" rx="112" fill={`url(#${gPlate})`} />
      <rect
        x="29"
        y="29"
        width="454"
        height="454"
        rx="107"
        stroke={`url(#${gRim})`}
        strokeWidth="4.5"
      />

      {/* Left Horn (Gold, hollow curve) */}
      <path
        fillRule="evenodd"
        fill={`url(#${gGold})`}
        d="M 55.8,162.2 L 183.2,162.2 L 183.2,247.6 C 121.6,244.8 74.0,214.0 55.8,162.2 Z M 81.0,176.2 C 97.8,207.0 130.0,225.2 169.2,230.8 L 169.2,176.2 Z"
      />

      {/* Main P Stem & Loop (Gold) */}
      <path
        fill={`url(#${gGold})`}
        d="M 169.2,144.0 L 265.8,144.0 A 70.0 70.0 0 1 1 265.8,284.0 L 247.6,284.0 L 247.6,306.4 L 233.6,314.8 L 233.6,270.0 L 265.8,270.0 A 54.6 54.6 0 1 0 265.8,159.4 L 183.2,159.4 L 183.2,179.0 L 169.2,179.0 Z"
      />

      {/* Inner P Vertical Stem & Left Foot (Gold) */}
      <path
        fillRule="evenodd"
        fill={`url(#${gGold})`}
        d="M 201.4,180.4 L 215.4,180.4 L 215.4,292.4 C 215.4,320.4 197.2,334.4 167.8,340.0 L 167.8,354.0 L 214.0,354.0 C 226.6,335.8 244.8,326.0 265.8,326.0 L 265.8,341.4 C 246.2,341.4 229.4,351.2 221.0,368.0 L 152.4,368.0 L 152.4,328.8 C 184.6,323.2 201.4,310.6 201.4,289.6 Z"
      />

      {/* Soccer Ball (Gold + Dark Cutouts) */}
      <circle cx="265.8" cy="215.4" r="40.6" fill={`url(#${gGold})`} />
      <circle cx="265.8" cy="215.4" r="34.3" fill="#0d161d" />
      <circle cx="265.8" cy="215.4" r="31.5" fill={`url(#${gGold})`} />
      <polygon points="265.8,203.36 274.7,197.15 275.62,188.43 255.98,188.43 256.9,197.15" fill="#0d161d" />
      <polygon points="283.25,191.39 281.9,185.11 289.63,190.73" fill="#0d161d" />
      <polygon points="277.25,211.68 285.9,218.23 294.48,216.4 288.42,197.73 280.4,201.3" fill="#0d161d" />
      <polygon points="294.03,224.57 299.58,221.36 296.63,230.44" fill="#0d161d" />
      <polygon points="272.88,225.14 269.33,235.39 273.71,242.99 289.59,231.45 283.72,224.93" fill="#0d161d" />
      <polygon points="265.8,245.08 270.57,249.37 261.03,249.37" fill="#0d161d" />
      <polygon points="258.72,225.14 247.88,224.93 242.01,231.45 257.89,242.99 262.27,235.39" fill="#0d161d" />
      <polygon points="237.57,224.57 234.97,230.44 232.02,221.36" fill="#0d161d" />
      <polygon points="254.35,211.68 251.2,201.3 243.18,197.73 237.12,216.4 245.7,218.23" fill="#0d161d" />
      <polygon points="248.35,191.39 241.97,190.73 249.7,185.11" fill="#0d161d" />

      {/* Right Side F + Right Foot (White) */}
      <path
        fill="#ffffff"
        d="M 323.2,144.0 L 452.0,144.0 L 428.2,191.6 L 345.6,191.6 L 345.6,177.6 L 418.4,177.6 L 429.6,158.0 L 323.2,158.0 Z"
      />
      <path
        fill="#ffffff"
        d="M 344.2,177.6 L 361.0,177.6 L 361.0,208.4 L 405.8,208.4 L 397.4,222.4 L 361.0,222.4 C 358.2,251.8 345.6,277.0 331.6,293.8 C 341.4,312.0 358.2,324.6 379.2,328.8 L 379.2,368.0 L 310.6,368.0 C 302.2,351.2 285.4,341.4 265.8,341.4 L 265.8,326.0 C 286.8,326.0 305.0,335.8 317.6,354.0 L 363.8,354.0 L 363.8,340.0 C 337.2,334.4 319.0,319.0 314.8,292.4 C 333.0,271.4 344.2,244.8 344.2,211.2 Z"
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
