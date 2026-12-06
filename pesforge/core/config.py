"""User settings shared by the GUI, RPC daemon, and CLIs.

Stored in ~/.config/pesforge/config.json (override with PESFORGE_CONFIG or legacy SPFL_CONFIG).
Env overrides: PESFORGE_DIR / SPFL_DIR, PESFORGE_STATE / SPFL_STATE.
"""

from __future__ import annotations

import glob
import json
import os
import shutil

VERSION = "2.0"
APP_NAME = "PESForge"

CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
DATA_HOME = os.environ.get("XDG_DATA_HOME") or "~/.local/share"

CONFIG_PATH = os.path.expanduser(
    os.environ.get(
        "PESFORGE_CONFIG",
        os.environ.get("SPFL_CONFIG", os.path.join(CONFIG_HOME, "pesforge", "config.json")),
    )
)
OLD_CONFIG_PATH = os.path.expanduser(os.path.join(CONFIG_HOME, "spfl27-editor", "config.json"))
DEFAULT_GAME_DIR = ""
DEFAULT_STATE_DIR = os.path.expanduser(os.path.join(DATA_HOME, "pesforge"))
OLD_STATE_DIR = os.path.expanduser(os.path.join(DATA_HOME, "spfl27-editor"))

DEFAULTS = {
    "game_dir": DEFAULT_GAME_DIR,
    "database": "",
    "pes2015_dir": "",
    "pes2019_dir": "",
    "pes5_dir": "",
    "pes6_dir": "",
    "backups_dir": "",
    "max_backups": 50,
    "theme": "amber",
    "mode": "",
    "window": "",
    "hide_blank_slots": True,
    "recent_databases": [],
}

SEARCH_ROOTS = (
    "~/Games",
    "~/games",
    "~/.local/share/Steam/steamapps/common",
    "~/.steam/steam/steamapps/common",
    "~/.local/share/lutris/games",
    "~/Documents",
    "/run/media",
    "/media",
)
MAX_DEPTH = 4
SKIP_DIRS = {
    "node_modules",
    "shadercache",
    "compatibilitytools.d",
    "__pycache__",
    "wineprefixes",
    "prefix",
    ".git",
}


def init_paths() -> None:
    """One-time migration from legacy `spfl27-editor` config/state folders."""
    if (
        os.environ.get("PESFORGE_CONFIG")
        or os.environ.get("SPFL_CONFIG")
        or os.environ.get("PESFORGE_STATE")
        or os.environ.get("SPFL_STATE")
    ):
        return
    if not os.path.exists(CONFIG_PATH) and os.path.exists(OLD_CONFIG_PATH):
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        shutil.copy2(OLD_CONFIG_PATH, CONFIG_PATH)
    if not os.path.isdir(DEFAULT_STATE_DIR) and os.path.isdir(OLD_STATE_DIR):
        try:
            os.rename(OLD_STATE_DIR, DEFAULT_STATE_DIR)
        except OSError:
            pass


def find_databases(roots=None) -> list[str]:
    """Every `data_s*.cpk` under the usual install folders, newest first."""
    hits: list[str] = []
    roots = SEARCH_ROOTS if roots is None else roots
    for root in roots:
        root = os.path.expanduser(root)
        if not os.path.isdir(root):
            continue
        base = root.rstrip(os.sep).count(os.sep)
        for dirpath, dirnames, filenames in os.walk(root):
            if dirpath.count(os.sep) - base >= MAX_DEPTH:
                dirnames[:] = []
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS]
            for name in filenames:
                if name.startswith("data_s") and name.endswith(".cpk"):
                    hits.append(os.path.join(dirpath, name))
    hits.sort(
        key=lambda p: (
            os.path.basename(p) != "data_s2627.cpk",
            -os.path.getmtime(p) if os.path.exists(p) else 0,
        )
    )
    return hits


def edit_save_files() -> list[str]:
    """Return paths to any in-game `EDIT00000000` files that shadow CPK edits."""
    patterns = (
        "~/.local/share/wineprefixes/*/drive_c/users/*/Documents/SPGAME/Football Life/*/save/EDIT*",
        "~/.local/share/wineprefixes/*/drive_c/users/*/Documents/KONAMI/*/save/EDIT*",
        "~/Documents/KONAMI/*/save/EDIT*",
    )
    hits: list[str] = []
    seen: set[str] = set()
    for pattern in patterns:
        for path in glob.glob(os.path.expanduser(pattern)):
            if os.path.basename(path) == "EDIT00000000" and os.path.isfile(path):
                real = os.path.realpath(path)
                if real not in seen:
                    seen.add(real)
                    hits.append(path)
    return hits


def database_path(folder: str) -> str:
    dl = os.path.join(os.path.expanduser(folder or ""), "download")
    try:
        names = [n for n in os.listdir(dl) if n.startswith("data_s") and n.endswith(".cpk")]
    except OSError:
        names = []
    names.sort(key=lambda n: (n != "data_s2627.cpk", n))
    return os.path.join(dl, names[0] if names else "data_s2627.cpk")


def has_database(folder: str) -> bool:
    return bool(folder) and os.path.isfile(database_path(folder))


def imported_database(cfg=None) -> str:
    path = os.path.expanduser(((cfg or {}).get("database") or "").strip())
    return path if path and os.path.isfile(path) else ""


def current_database(folder: str, cfg=None) -> str:
    return imported_database(cfg) or database_path(folder)


def has_current_database(folder: str, cfg=None) -> bool:
    return bool(imported_database(cfg)) or has_database(folder)


def load() -> dict:
    init_paths()
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            cfg.update({k: v for k, v in data.items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return cfg


def save(cfg: dict) -> str:
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({k: cfg.get(k, DEFAULTS[k]) for k in DEFAULTS}, f, indent=2)
    return CONFIG_PATH


def record_recent_database(path: str, vintage: str, label: str) -> dict:
    """Remember up to 8 recently opened databases in config."""
    cfg = load()
    abs_path = os.path.abspath(path)
    recents = [r for r in cfg.get("recent_databases", []) if isinstance(r, dict) and r.get("path") != abs_path]
    recents.insert(0, {"path": abs_path, "name": os.path.basename(abs_path), "vintage": vintage, "label": label})
    cfg["recent_databases"] = recents[:8]
    save(cfg)
    return cfg


def state_dir() -> str:
    return os.path.expanduser(
        os.environ.get("PESFORGE_STATE") or os.environ.get("SPFL_STATE") or DEFAULT_STATE_DIR
    )


def game_dir(cfg=None) -> str:
    env = os.environ.get("PESFORGE_DIR") or os.environ.get("SPFL_DIR")
    if env and has_database(env):
        return env
    cfg = cfg if cfg is not None else load()
    folder = cfg["game_dir"]
    if has_database(folder):
        return folder
    for cpk in find_databases():
        found = os.path.dirname(os.path.dirname(cpk))
        cfg["game_dir"] = found
        try:
            save(cfg)
        except OSError:
            pass
        return found
    return folder


def backups_dir(cfg=None, state: str | None = None) -> str:
    cfg = cfg or load()
    return (
        os.path.expanduser(cfg["backups_dir"])
        if cfg["backups_dir"]
        else os.path.join(state or state_dir(), "backups")
    )
