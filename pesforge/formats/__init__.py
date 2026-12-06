"""Registry of supported PES release codecs."""

from __future__ import annotations

import os

from . import pes5, pes6, pes2015, pes2019, pes2021

VINTAGES = {
    "pes2021": {
        "label": "SP Football Life / PES 2021",
        "short_label": "PES 2021 / FL",
        "module": pes2021,
        "env": "SPFL_DIR",
        "cfg_key": "game_dir",
        "exe": ("FL_2027.exe", "PES2021.exe"),
        "game_file": os.path.join("download", "data_s2627.cpk"),
    },
    "pes2019": {
        "label": "PES 2019",
        "short_label": "PES 2019",
        "module": pes2019,
        "env": "PES2019_DIR",
        "cfg_key": "pes2019_dir",
        "exe": ("PES2019.exe",),
        "game_file": os.path.join("Data", "dt10_x64.cpk"),
    },
    "pes2015": {
        "label": "PES 2015",
        "short_label": "PES 2015",
        "module": pes2015,
        "env": "PES2015_DIR",
        "cfg_key": "pes2015_dir",
        "exe": ("PES2015.exe",),
        "game_file": os.path.join("Data", "dt10.cpk"),
    },
    "pes5": {
        "label": "PES 5",
        "short_label": "PES 5",
        "module": pes5,
        "env": "PES5_DIR",
        "cfg_key": "pes5_dir",
        "exe": ("pes5.exe",),
    },
    "pes6": {
        "label": "PES 6",
        "short_label": "PES 6",
        "module": pes6,
        "env": "PES6_DIR",
        "cfg_key": "pes6_dir",
        "exe": ("pes6.exe",),
    },
}

EDITABLE = tuple(VINTAGES)
VINTAGE_NAMES = {k: v["label"] for k, v in VINTAGES.items()}
