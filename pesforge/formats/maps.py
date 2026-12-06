"""PES / eFootball ability, skill, and playing-style tables."""

from __future__ import annotations

import json

from pesforge.data import read_data

_RAW = json.loads(read_data("pesdb_maps.json"))

ABILITIES = {k: [a["name"] for a in v] for k, v in _RAW["abilities"].items()}
SKILLS = {k: [(s["id"], s["name"]) for s in v] for k, v in _RAW["skills"].items()}
PLAYING_STYLES = list(_RAW["playing_styles"])

ALIASES = {
    "SetPieceTaking": "PlaceKicking",
}
_ALIASES_BOTH = dict(ALIASES)
_ALIASES_BOTH.update({dst: src for src, dst in ALIASES.items()})


def abilities(version: str = "PES2021") -> list[str]:
    return ABILITIES.get(version + "Abilities", [])


def skills(version: str = "PES2021") -> list[tuple[int, str]]:
    return SKILLS.get(version + "Skills", [])


def _props(version: str) -> dict[str, str]:
    rows = _RAW["abilities"].get(version + "Abilities", [])
    return {a["prop"]: a["name"] for a in rows}


def convert_stats(values: dict, src: str = "EFootball", dst: str = "PES2021") -> dict:
    src_props = _props(src)
    dst_props = _props(dst)
    src_by_name = {
        a["name"].lower(): a["prop"]
        for a in _RAW["abilities"].get(src + "Abilities", [])
    }
    out, unmapped = {}, []
    for key, value in values.items():
        prop = key if key in src_props else src_by_name.get(str(key).lower(), key)
        target = _ALIASES_BOTH.get(prop, prop)
        if target in dst_props:
            out[target] = value
        else:
            unmapped.append(src_props.get(prop, key))
    return {"stats": out, "unmapped": unmapped}


def skill_id(label: str) -> int | None:
    want = _norm(label)
    for skill_id_, name in skills():
        if _norm(name) == want:
            return skill_id_
    return None


def _norm(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())
