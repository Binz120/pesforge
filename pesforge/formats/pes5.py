"""PES 5 (classic era) option file database codec."""

from __future__ import annotations

import glob
import os
import struct

from pesforge.core import backups as _backups
from pesforge.formats._classic import (
    CREATED,
    EDIT_SAVE,
    KEYPC,
    NAME_LEN,
    NATIONAL_MAX,
    PLAYERS,
    REC,
    SIG_OFF,
    TEAM_REC,
    ClassicAssignmentTable as AssignmentTable,
    ClassicPlayerTable,
    ClassicTeamTable as TeamTable,
    NotAnOptionFile,
    block_sums,
    cipher_blocks,
    classic_club_name,
    classic_squad,
    convert,
    encode_name,
    encode_shirt,
)

FILESIZE = 1250304
OPT_NAME = "KONAMI-WIN32PES5OPT"

KEY = [
    1815549542, 1815549585, 1815549585, 1815549509, 1815549566, 1815549588, 1815549594, 1815549591, 1815549509, 1815549560, 1815549588, 1815549576, 1815549576, 1815549578, 1815549591, 1815549509,
    1815549548, 1815549574, 1815549586, 1815549578, 1815549509, 1815549542, 1815549591, 1815549578, 1815549509, 1815549543, 1815549578, 1815549585, 1815549588, 1815549587, 1815549580, 1815549509,
    1815549561, 1815549588, 1815549509, 1815549564, 1815549546, 1815549523, 1815549350, 1815549541, 1815549362, 1815549418, 1815549364, 1815549358, 1815549351, 1815549425, 1815549370, 1815549403,
    1815549351, 1815549426, 1815549351, 1815549389, 1815549371, 1815549462, 1815549366, 1815549390, 1815549351, 1815549421, 1815549380, 1815549394, 1815549372, 1815549363, 1815549351, 1815549418,
    1815549350, 1815549543, 1815549351, 1815549420, 1815549351, 1815549385, 1815549351, 1815549447, 1815549351, 1815549452, 1815549352, 1815549546, 1815549352, 1815549544, 1815549352, 1815549544,
    1815549352, 1815549361, 1815549351, 1815549425, 1815549352, 1815549579, 1815549350, 1815549568, 1815549352, 1815549571, 1815549351, 1815549461, 1815549358, 1815549473, 1815549366, 1815549383,
    1815549351, 1815549402, 1815549351, 1815549417, 1815549352, 1815549550, 1815549350, 1815549568, 1815549352, 1815549555, 1815549352, 1815549563, 1815549352, 1815549356, 1815549352, 1815549368,
    1815549351, 1815549418, 1815549364, 1815549385, 1815549369, 1815549353, 1815549351, 1815549402, 1815549351, 1815549417, 1815549351, 1815549383, 1815549351, 1815549454, 1815549369, 1815549598,
    1815549351, 1815549391, 1815549360, 1815549364, 1815549351, 1815549454, 1815549351, 1815549452, 1815549351, 1815549402, 1815549351, 1815549383, 1815549350, 1815549542, 1815549360, 1815549445,
    1815549366, 1815549552, 1815549351, 1815549391, 1815549372, 1815549362, 1815549351, 1815549441, 1815549351, 1815549421, 1815549351, 1815549383, 1815549361, 1815549415, 1815549365, 1815549585,
    1815549351, 1815549447, 1815549350, 1815549542, 1815549352, 1815549355, 1815549350, 1815549568, 1815549352, 1815549562, 1815549350, 1815549568, 1815549359, 1815549433, 1815549351, 1815549425,
    1815549352, 1815549600, 1815549352, 1815549358, 1815549352, 1815549368, 1815549352, 1815549578, 1815549352, 1815549543, 1815549352, 1815549542, 1815549351, 1815549418, 1815549352, 1815549579,
    1815549350, 1815549568, 1815549352, 1815549571, 1815549351, 1815549425, 1815549351, 1815549447, 1815549351, 1815549453, 1815549363, 1815549451, 1815549351, 1815549453, 1815549351, 1815549461,
    1815549351, 1815549404, 1815549351, 1815549454, 1815549351, 1815549425, 1815549351, 1815549426, 1815549352, 1815549558, 1815549350, 1815549568, 1815549352, 1815549349, 1815549351, 1815549422,
    1815549366, 1815549427, 1815549351, 1815549404, 1815549351, 1815549454, 1815549364, 1815549459, 1815549369, 1815549554, 1815549351, 1815549461, 1815549359, 1815549401, 1815549351, 1815549403,
    1815549351, 1815549454, 1815549351, 1815549402, 1815549350, 1815549542, 1815549351, 1815549398, 1815549351, 1815549412, 1815549351, 1815549452, 1815549351, 1815549419, 1815549351, 1815549402,
    1815549351, 1815549417, 1815549351, 1815549445, 1815549359, 1815549461, 1815549351, 1815549402, 1815549351, 1815549383, 1815549361, 1815549413, 1815549351, 1815549453, 1815549351, 1815549411,
    1815549351, 1815549396, 1815549351, 1815549420, 1815549350, 1815549542, 1815549364, 1815549385, 1815549369, 1815549353, 1815549363, 1815549587, 1815549351, 1815549444, 1815549351, 1815549452,
    1815549351, 1815549455, 1815549351, 1815549454, 1815549351, 1815549419, 1815549351, 1815549398, 1815549351, 1815549412, 1815549351, 1815549452, 1815549351, 1815549419, 1815549351, 1815549402,
    1815549351, 1815549417, 1815549351, 1815549445, 1815549366, 1815549599, 1815549367, 1815549453, 1815549351, 1815549402, 1815549351, 1815549417, 1815549351, 1815549421, 1815549351, 1815549383,
    1815549363, 1815549371, 1815549351, 1815549422, 1815549351, 1815549421, 1815549351, 1815549454, 1815549351, 1815549425, 1815549351, 1815549418, 1815549352, 1815549580, 1815549352, 1815549358,
    1815549352, 1815549594, 1815549352, 1815549360, 1815549371, 1815549581, 1815549363, 1815549603, 1815549351, 1815549425, 1815549351, 1815549410, 1815549351, 1815549444, 1815549351, 1815549422,
    1815549357, 1815549416, 1815549362, 1815549355, 1815549358, 1815549408, 1815549351, 1815549402, 1815549351, 1815549441, 1815549351, 1815549404, 1815549350, 1815549543, 1815549477,
]

BLOCK = [12, 5144, 9508, 14044, 36872, 657712, 803608, 822940, 969192, 1228568]
BLOBSIZE = [4948, 1232, 4520, 22816, 620000, 145880, 19320, 146240, 259364, 21016]
PLAYER_BYTES = BLOBSIZE[4]
CREATED_BYTES = BLOBSIZE[3]
_XOR_C, _SUB_C = 0x6C371625, 1815549477


def _cipher(buf: bytearray, enc: bool) -> None:
    cipher_blocks(buf, enc, BLOCK, BLOBSIZE, KEY, _XOR_C, _SUB_C)


def _sums(buf: bytes | bytearray) -> list[int]:
    return block_sums(buf, BLOCK, BLOBSIZE)


def load(path: str):
    with open(path, "rb") as f:
        buf = bytearray(f.read())
    if len(buf) != FILESIZE:
        raise NotAnOptionFile(f"{path}: {len(buf):,} bytes, not a PC PES 5 option file ({FILESIZE:,})")
    if buf[SIG_OFF:SIG_OFF + 4] != b"\xe7\xb0\x05\xfa":
        raise NotAnOptionFile(f"{path}: no PES 5 option-file signature at {SIG_OFF:#x}")
    convert(buf)
    bad = []
    for i, s in enumerate(_sums(buf)):
        stored = struct.unpack_from("<I", buf, BLOCK[i] - 8)[0]
        if stored != s:
            bad.append((i, hex(stored), hex(s)))
    _cipher(buf, enc=False)
    return buf, bad


def save(data: bytes | bytearray, path: str) -> None:
    buf = bytearray(data)
    _cipher(buf, enc=True)
    for i, s in enumerate(_sums(buf)):
        struct.pack_into("<I", buf, BLOCK[i] - 8, s)
    convert(buf)
    with open(path, "wb") as f:
        f.write(buf)


def _bits(off: int, shift: int, mask: int, add: int = 0) -> tuple[int, int, int]:
    return ((47 + off) * 8 + shift, mask.bit_length(), add)


_STATS = (
    ("Attack", 7, 0, 127), ("Defence", 7, 7, 127), ("Balance", 9, 0, 127),
    ("Stamina", 9, 7, 127), ("Speed", 10, 6, 127), ("Acceleration", 11, 5, 127),
    ("Response", 13, 0, 127), ("Agility", 13, 7, 127), ("Dribble Accuracy", 14, 6, 127),
    ("Dribble Speed", 15, 5, 127), ("Short Pass Accuracy", 17, 0, 127),
    ("Short Pass Speed", 17, 7, 127), ("Long Pass Accuracy", 18, 6, 127),
    ("Long Pass Speed", 19, 5, 127), ("Shot Accuracy", 21, 0, 127),
    ("Shot Power", 21, 7, 127), ("Shot Technique", 22, 6, 127), ("Free Kick", 23, 5, 127),
    ("Curling", 25, 0, 127), ("Heading", 25, 7, 127), ("Jump", 26, 6, 127),
    ("Technique", 29, 0, 127), ("Aggression", 29, 7, 127), ("Mentality", 30, 6, 127),
    ("GK Ability", 31, 5, 127), ("Team Work", 33, 0, 127),
)
_BIO = (
    ("Height", 41, 0, 63, 148), ("Weight", 41, 6, 127, 0), ("Age", 62, 5, 31, 15),
    ("Nationality", 63, 2, 127, 0), ("Condition", 34, 2, 7, 1), ("Consistency", 33, 7, 7, 1),
    ("Weak Foot Accuracy", 34, 5, 7, 1), ("Weak Foot Frequency", 35, 0, 7, 1),
    ("Injury Tolerance", 35, 3, 3, 0), ("Position", 6, 4, 15, 0), ("Foot", 5, 0, 1, 0),
    ("Playing Style", 6, 0, 3, 1),
)
_SPECIALS = (
    ("Dribbling", 24, 4), ("Tactical Dribble", 24, 5), ("Positioning", 24, 6), ("Reaction", 24, 7),
    ("Playmaking", 28, 4), ("Passing", 28, 5), ("Scoring", 28, 6), ("1-1 Scoring", 28, 7),
    ("Post Player", 32, 4), ("Lines", 32, 5), ("Middle Shooting", 32, 6), ("Side", 32, 7),
    ("Centre", 35, 5), ("Penalties", 35, 6), ("1-Touch Pass", 35, 7), ("Outside", 36, 0),
    ("Marking", 36, 1), ("Sliding Tackle", 36, 2), ("Covering", 36, 3), ("D-Line Control", 36, 4),
    ("Penalty Stopper", 36, 5), ("1-on-1 Stopper", 36, 6), ("Long Throw", 36, 7),
)

ABILITIES = tuple(label for label, _o, _s, _m in _STATS)
SKILLS = tuple(label for label, _o, _s in _SPECIALS)
COM_STYLES = ()
STYLE_NAMES = None

POSITION_NAMES = ("GK", "?", "CWP", "CBT", "SB", "DM", "WB", "CM", "SM", "AM", "WG", "SS", "CF")
NATION_NAMES = (
    "Austria", "Belgium", "Bulgaria", "Croatia", "Czech Republic", "Denmark", "England",
    "Finland", "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia",
    "Netherlands", "Northern Ireland", "Norway", "Poland", "Portugal", "Romania", "Russia",
    "Scotland", "Serbia and Montenegro", "Slovakia", "Slovenia", "Spain", "Sweden",
    "Switzerland", "Turkey", "Ukraine", "Wales", "Cameroon", "Cote d'Ivoire", "Morocco",
    "Nigeria", "Senegal", "South Africa", "Tunisia", "Costa Rica", "Mexico", "USA", "Argentina",
    "Brazil", "Chile", "Colombia", "Ecuador", "Paraguay", "Peru", "Uruguay", "Venezuela",
    "China", "Iran", "Japan", "Saudi Arabia", "South Korea", "Australia", "Albania", "Armenia",
    "Belarus", "Bosnia and Herzegovina", "Cyprus", "Georgia", "Estonia", "Faroe Islands",
    "Iceland", "Israel", "Lithuania", "Luxembourg", "Macedonia", "Moldova", "Algeria", "Angola",
    "Burkina Faso", "Cape Verde", "Congo", "DR Congo", "Egypt", "Equatorial Guinea", "Gabon",
    "Gambia", "Ghana", "Guinea", "Guinea-Bissau", "Liberia", "Libya", "Mali", "Mauritius",
    "Mozambique", "Namibia", "Sierra Leone", "Togo", "Zambia", "Zimbabwe", "Canada", "Grenada",
    "Guadeloupe", "Guatemala", "Honduras", "Jamaica", "Martinique", "Netherlands Antilles",
    "Panama", "Trinidad and Tobago", "Bolivia", "Guyana", "Uzbekistan", "New Zealand",
    "Free Nationality",
)

BIO_LABELS = (
    "Age", "Height", "Weight", "Nationality", "Consistency", "Condition",
    "Weak Foot Accuracy", "Weak Foot Frequency", "Injury Tolerance",
)
BIO_RANGES = {
    "Height": (148, 211), "Weight": (40, 127), "Age": (15, 46),
    "Nationality": (0, len(NATION_NAMES) - 1), "Consistency": (1, 8),
    "Condition": (1, 8), "Weak Foot Accuracy": (1, 8), "Weak Foot Frequency": (1, 8),
    "Injury Tolerance": (0, 2),
}
CHOICE_FIELDS = {"Injury Tolerance": ("C", "B", "A")}
NAME_SLOTS = (("Name", "full"), ("Shirt Name", "shirt"))
OVR_POSITION = {0: 0, 2: 1, 3: 1, 4: 2, 5: 4, 6: 2, 7: 5, 8: 6, 9: 8, 10: 9, 11: 11, 12: 12}

FIELD_BY_LABEL = {}
for _label, _off, _shift, _mask in _STATS:
    FIELD_BY_LABEL[_label] = _bits(_off, _shift, _mask)
for _label, _off, _shift, _mask, _add in _BIO:
    FIELD_BY_LABEL[_label] = _bits(_off, _shift, _mask, _add)
for _label, _off, _shift in _SPECIALS:
    FIELD_BY_LABEL["Skill: " + _label] = _bits(_off, _shift, 1)


class PlayerTable(ClassicPlayerTable):
    FIELD_BY_LABEL = FIELD_BY_LABEL
    ABILITIES = ABILITIES


CLUB_BLOCK = BLOCK[6]
CLUB_REC = 140
CLUBS = 138
SQUAD_BLOCK = BLOCK[5]


def club_name(data: bytes | bytearray, c: int) -> str:
    return classic_club_name(data, CLUB_BLOCK, CLUB_REC, c)


def squad(data: bytes | bytearray, team: int):
    return classic_squad(data, SQUAD_BLOCK, 9746, 1702, team - 64)


def team_blob(data: bytes | bytearray) -> bytes:
    out = bytearray()
    for c in range(CLUBS):
        name = club_name(data, c).encode("utf-8")[:TEAM_REC - 2]
        out += struct.pack("<H", 64 + c) + name + b"\x00" * (TEAM_REC - 2 - len(name))
    return bytes(out)


def assignment_blob(data: bytes | bytearray) -> bytes:
    out = bytearray()
    for team in range(64, 64 + CLUBS):
        ids, numbers = squad(data, team)
        for pid, number in zip(ids, numbers):
            if pid in (0, 0xFFFF) or number is None:
                continue
            out += struct.pack("<HHB", pid, team, min(number, 255)) + b"\x00"
    return bytes(out)


def backup_file(path: str, backup_dir: str | None, tag: str = "Player"):
    return _backups.backup_whole_file(path, backup_dir, "pes5", tag=tag, ext=".bin", subdir=True)


def backup_list(backup_dir: str) -> list[str]:
    return _backups.backup_list(backup_dir, vintage="pes5", subdir=True)


def restore_backup(base: str) -> dict:
    return _backups.restore_backup(base)


class Cpk:
    def __init__(self, path: str):
        self.path = path
        size = os.path.getsize(path)
        if size != FILESIZE:
            raise NotAnOptionFile(f"{path}: {size:,} bytes, not a PC PES 5 option file ({FILESIZE:,})")
        self.data, self.bad_sums = load(path)

    def __str__(self) -> str:
        return f"{os.path.basename(self.path)} (PES 5 option file)"

    def read_raw(self, stem: str):
        if stem == "Player":
            return (
                bytes(self.data[BLOCK[4]:BLOCK[4] + PLAYER_BYTES])
                + bytes(self.data[BLOCK[3]:BLOCK[3] + CREATED_BYTES]),
                None,
            )
        if stem == "Team":
            return team_blob(self.data), None
        if stem == "PlayerAssignment":
            return assignment_blob(self.data), None
        raise KeyError(f"{stem} not in {self.path}")

    def read_table(self, stem: str):
        return PlayerTable(*self.read_raw(stem))

    def patch(self, stem: str, payload: bytes, backup_dir: str | None = None) -> None:
        if stem != "Player":
            raise KeyError(f"a PES 5 option file edits players only: {stem}")
        want = PLAYER_BYTES + CREATED_BYTES
        if len(payload) != want:
            raise ValueError(f"player payload is {len(payload):,} bytes, expected {want:,}")
        backup_file(self.path, backup_dir, "Player")
        self.data[BLOCK[4]:BLOCK[4] + PLAYER_BYTES] = payload[:PLAYER_BYTES]
        self.data[BLOCK[3]:BLOCK[3] + CREATED_BYTES] = payload[PLAYER_BYTES:]
        save(self.data, self.path)


GAME_DIRS = (
    "~/Games/PES 5 Original Season",
    "~/Games/Pro Evolution Soccer 5",
    "~/Games/*",
    "~/.wine/drive_c/Program Files*/Pro Evolution Soccer 5",
    "~/.local/share/wineprefixes/*/drive_c/Program Files*/Pro Evolution Soccer 5",
    "~/.steam/steam/steamapps/common/Pro Evolution Soccer 5",
    "~/.local/share/Steam/steamapps/common/Pro Evolution Soccer 5",
)
LIVE_FILES = (
    "~/Documents/P5OSOF/Pro Evolution Soccer 5/save/folder1/" + OPT_NAME,
    "~/Documents/KONAMI/Pro Evolution Soccer 5/save/folder1/" + OPT_NAME,
)


def is_pes5_dir(path: str) -> bool:
    if not path:
        return False
    try:
        names = {n.lower() for n in os.listdir(path)}
    except OSError:
        return False
    return "pes5.exe" in names


def find_game_dir() -> str:
    env = os.environ.get("PES5_DIR")
    for pattern in ([env] if env else []) + [os.path.expanduser(p) for p in GAME_DIRS]:
        for path in glob.glob(pattern) if ("*" in pattern or "?" in pattern) else [pattern]:
            if is_pes5_dir(path):
                return path
    return ""


def live_option_file() -> str:
    for pattern in LIVE_FILES:
        path = os.path.expanduser(pattern)
        if os.path.isfile(path):
            return path
    return ""


def option_file(folder: str) -> str:
    folder = os.path.abspath(folder)
    here = [
        p for p in (
            os.path.join(folder, OPT_NAME),
            os.path.join(folder, "save", "folder1", OPT_NAME),
            os.path.join(folder, "misc", "Option File", OPT_NAME),
        )
        if os.path.isfile(p)
    ]
    if is_pes5_dir(folder) or is_pes5_dir(os.path.dirname(folder)):
        return live_option_file() or (here[0] if here else "")
    return here[0] if here else ""


def database_cpks(folder: str) -> list[str]:
    found = option_file(folder)
    return [found] if found else []
