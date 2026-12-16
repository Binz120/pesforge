"""Colour tokens and WCAG contrast derivation for PESForge."""

from __future__ import annotations

BASE = {
    "forge": {
        "bg": "#0b1117", "panel": "#101820", "panel2": "#151f2b", "fg": "#f4f7fa",
        "dim": "#8b9cb0", "accent": "#ceac7c", "green": "#5ee0a0", "magenta": "#dd6f9f",
        "warn": "#e56363", "line": "#1e2c3a",
    },
    "amber": {
        "bg": "#110e0b", "panel": "#1a1511", "panel2": "#241d17", "fg": "#f5ece0",
        "dim": "#ab937c", "accent": "#f0a63f", "green": "#6fd68a", "magenta": "#dd6f9f",
        "warn": "#e56363", "line": "#36291e",
    },
    "crimson": {
        "bg": "#110b0d", "panel": "#1b1115", "panel2": "#26181e", "fg": "#f5e9ed",
        "dim": "#b28c98", "accent": "#f2586e", "green": "#5ee0a0", "magenta": "#c26ae0",
        "warn": "#e8b04b", "line": "#38222b",
    },
    "ice": {
        "bg": "#080d14", "panel": "#0f1723", "panel2": "#172232", "fg": "#e8f0fc",
        "dim": "#859cb7", "accent": "#52c7f2", "green": "#5ee0a0", "magenta": "#e070c0",
        "warn": "#e8b04b", "line": "#203044",
    },
    "pitch": {
        "bg": "#09100c", "panel": "#111b15", "panel2": "#18261e", "fg": "#eaf4ee",
        "dim": "#8ea998", "accent": "#5cd995", "green": "#a4e063", "magenta": "#e070b0",
        "warn": "#e8c05b", "line": "#21342a",
    },
}

LIGHT = {
    "forge": {
        "bg": "#f4f6f9", "panel": "#ffffff", "panel2": "#e9eef4", "fg": "#0f1722",
        "dim": "#526377", "accent": "#8f6b35", "green": "#1d7a4c", "magenta": "#a03a72",
        "warn": "#b8382c", "line": "#d3dce6",
    },
    "amber": {
        "bg": "#f6f3ee", "panel": "#fffefc", "panel2": "#ece5da", "fg": "#281e14",
        "dim": "#6a5d4e", "accent": "#b07219", "green": "#2b874a", "magenta": "#a03a72",
        "warn": "#b8382c", "line": "#dad0c2",
    },
}

LIGHT_TINT = 0.13
CHOICES = (("forge", "Forge"), ("amber", "Amber"), ("crimson", "Crimson"), ("ice", "Ice"), ("pitch", "Pitch"))
DEFAULT = CHOICES[0][0]
WHITE, BLACK = "#ffffff", "#000000"

FLOORS = {
    "hint": 4.5,
    "bar_low": 3.0,
    "ghost": 3.0,
    "line_strong": 3.0,
    "accent_text": 4.5,
}


def light_base(name: str) -> dict[str, str]:
    if name in LIGHT:
        return LIGHT[name]
    hue = BASE.get(name, BASE[DEFAULT])["accent"]
    base = dict(LIGHT[DEFAULT])
    for token in ("bg", "panel", "panel2", "line", "dim"):
        base[token] = mix(base[token], hue, LIGHT_TINT)
    base["accent"] = away(hue, base["panel2"], 4.5)
    return base


def choice(cfg=None) -> str:
    name = (cfg or {}).get("theme") if isinstance(cfg, dict) else cfg
    return name if name in BASE else DEFAULT


def _rgb(text: str) -> tuple[int, int, int]:
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def mix(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))  # type: ignore[arg-type]


def _linear(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(color: str) -> float:
    r, g, b = _rgb(color)
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def toward(fg: str, ground: str, ratio: float) -> str:
    if contrast(fg, ground) <= ratio:
        return fg
    lo, hi = 0.0, 1.0
    for _ in range(24):
        mid = (lo + hi) / 2
        if contrast(mix(fg, ground, mid), ground) > ratio:
            lo = mid
        else:
            hi = mid
    return mix(fg, ground, hi)


def luminance_side(fg: str, ground: str) -> int:
    return 1 if luminance(fg) >= luminance(ground) else -1


def away(fg: str, ground: str, ratio: float) -> str:
    if contrast(fg, ground) >= ratio:
        return fg
    target = WHITE if luminance_side(fg, ground) > 0 else BLACK
    out = fg
    for step in range(1, 101):
        out = mix(fg, target, step / 100.0)
        if contrast(out, ground) >= ratio:
            return out
    return out


def ink_on(accent: str) -> str:
    start = BLACK if contrast(BLACK, accent) >= contrast(WHITE, accent) else WHITE
    return away(start, accent, 4.5)


def tokens(name: str = DEFAULT, mode: str = "dark") -> dict[str, str]:
    base = light_base(name) if mode == "light" else (BASE.get(name) or BASE[DEFAULT])
    bg, panel, panel2 = base["bg"], base["panel"], base["panel2"]
    accent, fg, dim = base["accent"], base["fg"], base["dim"]
    green, warn, magenta = base["green"], base["warn"], base["magenta"]
    gold = "#e5a93c" if mode != "light" else "#b6740e"
    return {
        "bg": bg,
        "panel": panel,
        "panel2": panel2,
        "elevated": mix(panel2, fg, 0.04) if mode != "light" else "#ffffff",
        "line": base["line"],
        "line_soft": toward(base["line"], bg, 1.6),
        "hover": mix(panel2, fg, 0.07),
        "sel": mix(panel2, accent, 0.22),
        "ink": mix(bg, accent, 0.10) if mode != "light" else ink_on(accent),
        "fg": fg,
        "dim": dim,
        "hint": away(away(toward(dim, bg, FLOORS["hint"]), panel, FLOORS["hint"]), panel2, FLOORS["hint"]),
        "line_strong": away(away(base["line"], panel, FLOORS["line_strong"]), bg, FLOORS["line_strong"]),
        "accent": accent,
        "accent_text": away(away(accent, panel, FLOORS["accent_text"]), panel2, FLOORS["accent_text"]),
        "accent_hi": mix(accent, fg, 0.22),
        "accent_lo": mix(accent, bg, 0.32),
        "green": green,
        "magenta": magenta,
        "warn": warn,
        "dirty": mix(panel2, accent, 0.18),
        "bar": mix(panel2, fg, 0.10),
        "bar_low": away(mix(accent, bg, 0.45), panel2, FLOORS["bar_low"]),
        "ghost": away(mix(fg, bg, 0.55), bg, FLOORS["ghost"]),
        "focus": accent,
        # Semantic rating tiers (0: <60, 1: 60-74, 2: 75-84, 3: 85-99)
        "tier0": dim,
        "tier1": gold,
        "tier2": green,
        "tier3": accent,
        "tier0_bg": mix(panel2, dim, 0.16),
        "tier1_bg": mix(panel2, gold, 0.18),
        "tier2_bg": mix(panel2, green, 0.18),
        "tier3_bg": mix(panel2, accent, 0.24),
        # Position category accents
        "pos_gk": "#eab308" if mode != "light" else "#a16207",
        "pos_def": "#60a5fa" if mode != "light" else "#1d4ed8",
        "pos_mid": "#4ade80" if mode != "light" else "#15803d",
        "pos_fwd": "#f87171" if mode != "light" else "#b91c1c",
    }


TOKEN_NAMES = tuple(tokens().keys())
