"""Shared vocabulary, ability groups, OVR model, country names, and 6-axis PES radar."""

from __future__ import annotations

import json

from pesforge.data import read_data


def country_names() -> dict[int, str]:
    try:
        raw = json.loads(read_data("countries.json"))
        return {int(code): name for code, name in raw.items()}
    except (OSError, ValueError, AttributeError):
        return {}


COUNTRIES = country_names()

STYLE_NAMES_FALLBACK = (
    "None", "Goal Poacher", "Dummy Runner", "Fox in the Box", "Prolific Winger",
    "Classic No. 10", "Hole Player", "Box-to-Box", "Anchor Man", "The Destroyer",
    "Extra Frontman", "Offensive Full-back", "Defensive Full-back", "Target Man",
    "Creative Playmaker", "Build Up", "Offensive Goalkeeper", "Defensive Goalkeeper",
    "Roaming Flank", "Cross Specialist", "Orchestrator", "Full-back Finisher",
    "None 22", "None 23", "None 24", "None 25", "None 26", "None 27",
    "None 28", "None 29", "None 30", "None 31",
)

# Position -> [(PES 2021 stat label, weight)]
OVR_MODEL = {
    0: [("GK Awareness", .24), ("GK Reflexes", .22), ("GK Reach", .22),
        ("GK Catching", .14), ("GK Clearing", .14), ("Jump", .04)],
    1: [("Defensive Awareness", .35), ("Ball Winning", .30), ("Physical Contact", .18),
        ("Header", .08), ("Jump", .05), ("Aggression", .04)],
    2: [("Speed", .20), ("Acceleration", .18), ("Stamina", .15), ("Defensive Awareness", .18),
        ("Ball Winning", .15), ("Low Pass", .08), ("Ball Control", .06)],
    4: [("Low Pass", .25), ("Lofted Pass", .20), ("Ball Control", .15), ("Tight Possession", .10),
        ("Defensive Awareness", .10), ("Ball Winning", .10), ("Stamina", .10)],
    5: [("Low Pass", .22), ("Lofted Pass", .18), ("Ball Control", .15), ("Tight Possession", .10),
        ("Offensive Awareness", .15), ("Stamina", .10), ("Ball Winning", .10)],
    6: [("Speed", .20), ("Acceleration", .18), ("Dribbling", .16), ("Ball Control", .14),
        ("Low Pass", .14), ("Stamina", .18)],
    8: [("Offensive Awareness", .20), ("Ball Control", .20), ("Dribbling", .15), ("Low Pass", .15),
        ("Finishing", .15), ("Acceleration", .15)],
    9: [("Speed", .22), ("Acceleration", .20), ("Dribbling", .18), ("Ball Control", .15),
        ("Finishing", .15), ("Offensive Awareness", .10)],
    11: [("Offensive Awareness", .22), ("Finishing", .20), ("Dribbling", .15), ("Ball Control", .15),
         ("Speed", .14), ("Acceleration", .14)],
    12: [("Offensive Awareness", .22), ("Finishing", .22), ("Ball Control", .12),
         ("Physical Contact", .10), ("Speed", .10), ("Header", .10), ("Jump", .10),
         ("Kicking Power", .04)],
}
OVR_MODEL[3] = OVR_MODEL[2]
OVR_MODEL[7] = OVR_MODEL[6]
OVR_MODEL[10] = OVR_MODEL[9]


def style_names(mod):
    return getattr(mod, "STYLE_NAMES", STYLE_NAMES_FALLBACK)


def country_name(mod, code: int) -> str:
    names = getattr(mod, "NATION_NAMES", None)
    if names:
        return names[code] if 0 <= code < len(names) else f"#{code}"
    return COUNTRIES.get(code, f"#{code}")


def ability_order(mod) -> tuple[str, ...]:
    return tuple(mod.ABILITIES)


ABILITY_GROUPS = (
    ("Attacking", (
        "Offensive Awareness", "Attacking Prowess", "Attack", "Ball Control",
        "Technique", "Dribbling", "Dribble Accuracy", "Dribble Speed",
        "Tight Possession", "Low Pass", "Short Pass Accuracy", "Short Pass Speed",
        "Lofted Pass", "Long Pass Accuracy", "Long Pass Speed", "Finishing",
        "Shot Accuracy", "Shot Technique", "Place Kicking", "Free Kick", "Curl",
        "Curling", "Swerve", "Heading", "Header",
    )),
    ("Defending", (
        "Defensive Awareness", "Defensive Prowess", "Defence", "Ball Winning",
        "Aggression",
    )),
    ("Physical", (
        "Speed", "Acceleration", "Explosive Power", "Kicking Power", "Shot Power",
        "Jump", "Physical Contact", "Balance", "Unwavering Balance", "Body Balance",
        "Stamina", "Response",
    )),
    ("Goalkeeping", (
        "GK Awareness", "Goalkeeping", "GK Ability", "GK Catching", "GK Catch",
        "GK Clearing", "Clearing", "GK Reflexes", "Reflexes", "GK Reach",
        "Coverage", "Saving",
    )),
)


def ability_group(label: str) -> str:
    for group, labels in ABILITY_GROUPS:
        if label in labels:
            return group
    return "Other"


def grouped_ability_order(mod) -> tuple[str, ...]:
    order = list(ability_order(mod))
    rank = {name: i for i, (name, _labels) in enumerate(ABILITY_GROUPS)}
    rank["Other"] = len(ABILITY_GROUPS)
    return tuple(
        label
        for _i, label in sorted(
            enumerate(order),
            key=lambda pair: (rank[ability_group(pair[1])], pair[0]),
        )
    )


def _vintage_key(mod) -> str:
    name = getattr(mod, "__name__", "")
    return name.rsplit(".", 1)[-1]


OVR_ALIASES = {
    "pes2019": {
        "Offensive Awareness": "Attacking Prowess",
        "Defensive Awareness": "Defensive Prowess",
        "Acceleration": "Explosive Power",
        "Balance": "Unwavering Balance",
        "GK Awareness": "Goalkeeping",
        "GK Reflexes": "Reflexes",
        "GK Reach": "Coverage",
        "GK Catching": "GK Catch",
        "GK Clearing": "Clearing",
        "Tight Possession": None,
        "Aggression": None,
    },
    "pes2015": {
        "Offensive Awareness": "Attacking Prowess",
        "Defensive Awareness": "Defensive Prowess",
        "Acceleration": "Explosive Power",
        "Balance": "Body Balance",
        "GK Awareness": "Goalkeeping",
        "GK Reflexes": "Saving",
        "GK Reach": "Saving",
        "GK Catching": "Saving",
        "GK Clearing": "Saving",
        "Tight Possession": None,
        "Aggression": None,
        "Physical Contact": None,
    },
    "pes5": {
        "Offensive Awareness": "Attack",
        "Defensive Awareness": "Defence",
        "Ball Control": "Technique",
        "Dribbling": "Dribble Accuracy",
        "Low Pass": "Short Pass Accuracy",
        "Lofted Pass": "Long Pass Accuracy",
        "Finishing": "Shot Accuracy",
        "Place Kicking": "Free Kick",
        "Curl": "Curling",
        "Header": "Heading",
        "GK Awareness": "GK Ability",
        "GK Catching": "GK Ability",
        "GK Reflexes": "GK Ability",
        "GK Reach": "GK Ability",
        "GK Clearing": "GK Ability",
        "Kicking Power": "Shot Power",
        "Physical Contact": "Balance",
        "Balance": "Balance",
        "Speed": "Speed",
        "Acceleration": "Acceleration",
        "Jump": "Jump",
        "Stamina": "Stamina",
        "Ball Winning": None,
        "Tight Possession": None,
    },
}
OVR_ALIASES["pes6"] = OVR_ALIASES["pes5"]


def _resolve_stat(values_map: dict[str, int], aliases: dict[str, str | None], label: str) -> int | None:
    target = aliases.get(label, label)
    if target == "Header" and target not in values_map:
        target = "Heading"
    if target is None:
        return None
    return values_map.get(target)


def overall_rating_from_values(values_map: dict[str, int], position: int, mod) -> int:
    """Compute OVR from an explicit {ability_label: value} map (supports current & original snapshots)."""
    aliases = OVR_ALIASES.get(_vintage_key(mod), {})
    mapped_pos = getattr(mod, "OVR_POSITION", {}).get(int(position), position)
    weights = OVR_MODEL.get(int(mapped_pos))
    if not weights:
        names = (
            "Offensive Awareness", "Defensive Awareness", "Finishing",
            "Speed", "Physical Contact", "Stamina",
        )
        vals = [v for n in names if (v := _resolve_stat(values_map, aliases, n)) is not None]
        return int(round(sum(vals) / len(vals))) if vals else 0
    total = used = 0.0
    for label, weight in weights:
        v = _resolve_stat(values_map, aliases, label)
        if v is None:
            continue
        total += v * weight
        used += weight
    return int(round(total / used)) if used else 0


def overall_rating(table, index: int, mod) -> int:
    """Weighted reference rating for record `index`."""
    aliases = OVR_ALIASES.get(_vintage_key(mod), {})
    fields = getattr(mod, "FIELD_BY_LABEL", {})
    pos_key = "Registered Position" if "Registered Position" in fields else "Position"
    position = table.get(index, pos_key)
    position = getattr(mod, "OVR_POSITION", {}).get(int(position), position)
    weights = OVR_MODEL.get(int(position))
    if not weights:
        names = (
            "Offensive Awareness", "Defensive Awareness", "Finishing",
            "Speed", "Physical Contact", "Stamina",
        )
        values = [
            table.get(index, aliases.get(n, n))
            for n in names
            if aliases.get(n, n) in fields
        ]
        return int(round(sum(values) / len(values))) if values else 0
    total = used = 0.0
    for label, weight in weights:
        target = aliases.get(label, label)
        if target == "Header" and target not in fields:
            target = "Heading"
        if target is None or target not in fields:
            continue
        total += table.get(index, target) * weight
        used += weight
    return int(round(total / used)) if used else 0


# Classic PES 6-axis stat hexagon definitions (outfield vs GK)
RADAR_OUTFIELD = (
    ("ATK", ("Offensive Awareness", "Finishing", "Attacking Prowess", "Attack", "Shot Accuracy")),
    ("TEC", ("Ball Control", "Dribbling", "Tight Possession", "Technique", "Dribble Accuracy")),
    ("PAS", ("Low Pass", "Lofted Pass", "Short Pass Accuracy", "Long Pass Accuracy", "Curl", "Curling")),
    ("DEF", ("Defensive Awareness", "Defensive Prowess", "Defence", "Ball Winning", "Aggression")),
    ("PHY", ("Physical Contact", "Balance", "Unwavering Balance", "Body Balance", "Stamina", "Jump")),
    ("SPD", ("Speed", "Acceleration", "Explosive Power", "Kicking Power", "Shot Power")),
)

RADAR_GK = (
    ("AWR", ("GK Awareness", "Goalkeeping", "GK Ability")),
    ("REF", ("GK Reflexes", "Reflexes", "Saving", "Response")),
    ("RCH", ("GK Reach", "Coverage", "Jump")),
    ("CTH", ("GK Catching", "GK Catch", "Ball Control", "Technique")),
    ("CLR", ("GK Clearing", "Clearing", "Kicking Power", "Shot Power")),
    ("PHY", ("Physical Contact", "Balance", "Body Balance", "Stamina")),
)


def radar_axes(values_map: dict[str, int], pos_name: str) -> list[dict[str, object]]:
    """Return 6 `{axis, value}` points for the PES hexagon radar."""
    spec = RADAR_GK if pos_name == "GK" else RADAR_OUTFIELD
    out = []
    for axis, candidates in spec:
        vals = [values_map[c] for c in candidates if c in values_map]
        score = round(sum(vals) / len(vals)) if vals else 40
        out.append({"axis": axis, "value": max(0, min(99, int(score)))})
    return out


def position_group(pos_name: str) -> str:
    p = pos_name.upper()
    if p == "GK":
        return "GK"
    if p in ("CB", "CBT", "CWP", "LB", "RB", "SB"):
        return "DEF"
    if p in ("DMF", "DM", "CMF", "CM", "LMF", "RMF", "SM", "AMF", "AM", "WB"):
        return "MID"
    if p in ("LWF", "RWF", "WG", "SS", "CF"):
        return "FWD"
    return "MID"


def tier_of(value: int) -> int:
    value = int(value)
    if value < 60:
        return 0
    if value < 75:
        return 1
    if value < 85:
        return 2
    return 3


def bulk_fields(mod) -> tuple[str, ...]:
    bios = (
        "Age", "Height", "Weight", "Form", "Weak Foot Usage", "Weak Foot Accuracy",
        "Injury Resistance", "Reputation", "Condition", "Consistency", "Weak Foot Frequency",
    )
    return ability_order(mod) + tuple(n for n in bios if n in mod.FIELD_BY_LABEL)


def field_range(mod, label: str) -> tuple[int, int]:
    _bit, width, add = mod.FIELD_BY_LABEL[label]
    hi = add + (1 << width) - 1
    if label in ability_order(mod):
        hi = min(hi, 99)
    return add, hi
