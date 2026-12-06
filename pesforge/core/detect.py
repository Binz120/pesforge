"""Content-based database release detection, folder resolution, and local install discovery."""

from __future__ import annotations

import os

from pesforge.core import config as settings
from pesforge.formats import EDITABLE, VINTAGE_NAMES, VINTAGES, pes5, pes6, pes2015, pes2019, pes2021
from pesforge.formats._common import mounted_packs

PROBE_LIMIT = 12
NOT_READ = (
    "Reads CRI CPK databases — PES 2021 / SP Football Life, PES 2019 and PES 2015 "
    "player records — and the classic option files, KONAMI-WIN32PES5OPT and "
    "KONAMI-WIN32PES6OPT (124-byte records). PES save files (EDIT00000000), "
    ".ted/.ced containers and spreadsheets are not read at all."
)


def game_dir(vintage: str) -> str:
    spec = VINTAGES[vintage]
    found = os.environ.get(spec["env"]) or settings.load().get(spec["cfg_key"], "")
    return found if found and os.path.isdir(found) else (spec["module"].find_game_dir() or "")


def vintage_database(vintage: str) -> str:
    game = game_dir(vintage)
    if not game:
        return ""
    spec = VINTAGES[vintage]
    named = os.path.join(game, spec["game_file"]) if spec.get("game_file") else ""
    if named and os.path.isfile(named):
        return named
    packs = spec["module"].database_cpks(game)
    return packs[0] if packs else named


def install_of(path: str) -> str:
    folder = os.path.dirname(os.path.abspath(path))
    return os.path.dirname(folder) if os.path.basename(folder) in ("download", "Data") else folder


def probe_database(path: str) -> tuple[str, str]:
    """Return `(vintage, note)` by inspecting the shape of the Player table."""
    attempts = (
        ("pes5", pes5.REC, lambda q: pes5.Cpk(q).read_raw("Player")[0]),
        ("pes6", pes6.REC, lambda q: pes6.Cpk(q).read_raw("Player")[0]),
        ("pes2019", pes2019.REC, lambda q: pes2019.Cpk2019(q).read_raw("Player")[0]),
        ("pes2015", pes2015.REC, lambda q: pes2015.Cpk2015(q).read_raw("Player")[0]),
        ("pes2021", pes2021.REC, lambda q: pes2021.table_rows(pes2021.table_blob(q, "Player"))),
    )
    missing, reasons = 0, []
    for vintage, rec, read in attempts:
        try:
            payload = read(path)
        except (pes5.NotAnOptionFile, pes6.NotAnOptionFile):
            missing += 1
            continue
        except KeyError:
            missing += 1
            continue
        except Exception as exc:
            reasons.append(f"{vintage} reader: {str(exc).splitlines()[0][:70]}")
            continue
        if payload and len(payload) % rec == 0:
            return vintage, f"{len(payload):,} bytes of player data, {len(payload) // rec:,} players"
        reasons.append(f"{vintage} reader returned {len(payload):,} bytes, not whole records")
    if missing == len(attempts):
        folder = os.path.dirname(os.path.abspath(path))
        try:
            others = [
                f for f in sorted(os.listdir(folder))
                if f.endswith(".cpk") and ("dt10" in f or "dt80" in f)
            ]
        except OSError:
            others = []
        note = "this CPK carries no Player table"
        if others:
            note += f"; in that folder try {', '.join(others[:3])}"
        return "no player table", note
    return "unreadable", reasons[0] if reasons else "no reader could open it"


def cpk_files(folder: str) -> list[str]:
    root = os.path.abspath(folder)
    dirs = [root, os.path.join(root, "Data"), os.path.join(root, "download")]
    try:
        children = sorted(os.listdir(root))
    except OSError:
        children = []
    for child in children:
        for sub in ("Data", "download"):
            dirs.append(os.path.join(root, child, sub))
    out: list[str] = []
    for one in dirs:
        try:
            names = sorted(os.listdir(one))
        except OSError:
            continue
        for name in names:
            path = os.path.join(one, name)
            if name.lower().endswith(".cpk") and path not in out:
                out.append(path)
    return out


def rank_cpk(path: str, packs=()) -> tuple[int, int]:
    name = os.path.basename(path)
    if name.startswith("data_s"):
        return (0, 0)
    if name in packs:
        return (1, len(packs) - list(packs).index(name))
    if name in ("dt10_x64.cpk", "dt10.cpk"):
        return (2, 0)
    if name.startswith("dt80"):
        return (3, 0)
    return (4, 0)


def pack_order(files: list[str]):
    for path in files:
        game = install_of(path)
        packs = mounted_packs(game) if game else []
        if packs:
            return packs
    return ()


def probe_candidates(files: list[str], packs=()) -> tuple[str, str, str]:
    tried = 0
    for path in sorted(files, key=lambda p: rank_cpk(p, packs)):
        if tried >= PROBE_LIMIT:
            break
        tried += 1
        vintage, note = probe_database(path)
        if vintage in VINTAGES:
            return path, vintage, note
    return "", "", ""


def find_database(folder: str) -> tuple[str, str, str]:
    files = cpk_files(folder)
    found, vintage, note = probe_candidates(files, pack_order(files))
    install = install_of(files[0]) if files else ""
    if install and os.path.abspath(install) == os.path.abspath(folder):
        install = ""
    if not found and install:
        ifiles = cpk_files(install)
        found, vintage, note = probe_candidates(ifiles, pack_order(ifiles))
    if found:
        return found, vintage, note
    option = pes5.option_file(folder) or pes6.option_file(folder)
    if option:
        vintage, note = probe_database(option)
        if vintage in VINTAGES:
            return option, vintage, note
    looked = ", ".join(sorted({os.path.dirname(p) or p for p in files})) or os.path.abspath(folder)
    note = f"no CPK with a player table in {looked}"
    if install:
        note += f", nor in {install}"
    return "", "no player table", note


def describe_database(path: str) -> tuple[list[str], bool]:
    vintage, note = probe_database(path)
    details = [
        f"file: {os.path.basename(path)}",
        f"detected: {VINTAGE_NAMES.get(vintage, vintage)} — {note}",
    ]
    can_load = vintage in VINTAGES
    if can_load:
        mod = VINTAGES[vintage]["module"]
        try:
            teams = mod.TeamTable(*mod.Cpk(path).read_raw("Team"))
            details.append(f"contents: {len(teams):,} clubs, {mod.REC}-byte player records")
        except Exception:
            pass
    return details, can_load


def describe_pick(path: str) -> tuple[list[str], bool, str]:
    if os.path.isdir(path):
        found, vintage, note = find_database(path)
        details = [f"folder: {os.path.abspath(path)}"]
        if found:
            details += [
                f"found: {os.path.relpath(found, os.path.abspath(path))}",
                f"detected: {VINTAGE_NAMES.get(vintage, vintage)} — {note}",
            ]
        else:
            details.append(f"detected: {VINTAGE_NAMES.get(vintage, vintage)} — {note}")
        return details, vintage in VINTAGES, found
    details, can_load = describe_database(path)
    if can_load:
        return details, True, path
    folder = os.path.dirname(os.path.abspath(path))
    found, vintage, note = find_database(folder)
    if found:
        return (
            [
                f"picked: {os.path.basename(path)} — no player table",
                f"found: {os.path.relpath(found, folder)}",
                f"detected: {VINTAGE_NAMES.get(vintage, vintage)} — {note}",
            ],
            vintage in VINTAGES,
            found,
        )
    return details, False, ""


def discover_installs() -> list[dict[str, str]]:
    """Return auto-discovered local PES installs across all 5 supported vintages."""
    found: list[dict[str, str]] = []
    for vintage in EDITABLE:
        spec = VINTAGES[vintage]
        db = vintage_database(vintage)
        if db and os.path.isfile(db):
            found.append(
                {
                    "vintage": vintage,
                    "label": spec["label"],
                    "short_label": spec["short_label"],
                    "path": db,
                    "filename": os.path.basename(db),
                    "game_dir": install_of(db),
                }
            )
    return found


def import_start_folder(last: str = "") -> str:
    if last and os.path.isdir(last):
        return last
    games = os.path.expanduser("~/Games")
    return games if os.path.isdir(games) else os.path.expanduser("~")
