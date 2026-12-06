"""PES 6 (classic era) option file database codec."""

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

FILESIZE = 1191936
OPT_NAME = "KONAMI-WIN32PES6OPT"

KEY = [
    2058578050, 2058578078, 2058578109, 2058578079, 2058578084, 2058578115, 2058578073, 2058578105, 2058578068, 2058578101, 2058578095, 2058578045, 2058578100, 2058578111, 2058578096, 2058578068,
    2058578101, 2058578117, 2058578115, 2058578071, 2058578064, 2058578045, 2058578078, 2058578085, 2058578062, 2058578116, 2058578109, 2058578045, 2058578115, 2058578076, 2058578049, 2058578093,
    2058578066, 2058578051, 2058578082, 2058578114, 2058578045, 2058578093, 2058578052, 2058578112, 2058578073, 2058578063, 2058578100, 2058578102, 2058578103, 2058578053, 2058578085, 2058578078,
    2058578077, 2058578115, 2058578076, 2058578086, 2058578116, 2058578111, 2058578083, 2058578109, 2058578072, 2058578047, 2058578081, 2058578049, 2058578074, 2058578048, 2058578086, 2058578110,
    2058578098, 2058578102, 2058578105, 2058578050, 2058578046, 2058578086, 2058578095, 2058578083, 2058578065, 2058578062, 2058578047, 2058578116, 2058578109, 2058578100, 2058578068, 2058578100,
    2058578109, 2058578104, 2058578079, 2058578084, 2058578084, 2058578083, 2058578084, 2058578098, 2058578096, 2058578070, 2058578068, 2058578110, 2058578094, 2058578045, 2058578114, 2058578082,
    2058578116, 2058578068, 2058578114, 2058578097, 2058578085, 2058578115, 2058578072, 2058578068, 2058578047, 2058578099, 2058578076, 2058578101, 2058578086, 2058578117, 2058578052, 2058578109,
    2058578070, 2058578050, 2058578118, 2058578046, 2058578109, 2058578098, 2058578099, 2058578064, 2058578048, 2058578103, 2058578069, 2058578075, 2058578068, 2058578085, 2058578110, 2058578111,
    2058578114, 2058578110, 2058578081, 2058578084, 2058578077, 2058578073, 2058578084, 2058578100, 2058578104, 2058578063, 2058578083, 2058578049, 2058578065, 2058578109, 2058578105, 2058578099,
    2058578105, 2058578062, 2058578069, 2058578070, 2058578065, 2058578066, 2058578047, 2058578100, 2058578107, 2058578077, 2058578062, 2058578050, 2058578113, 2058578080, 2058578065, 2058578083,
    2058578095, 2058578111, 2058578096, 2058578044, 2058578116, 2058578053, 2058578084, 2058578077, 2058578118, 2058578100, 2058578072, 2058578044, 2058578073, 2058578104, 2058578117, 2058578074,
    2058578069, 2058578110, 2058578050, 2058578045, 2058578045, 2058578047, 2058578047, 2058578106, 2058578064, 2058578099, 2058578095, 2058578063, 2058578067, 2058578068, 2058578049, 2058578108,
    2058578098, 2058578115, 2058578099, 2058578097, 2058578106, 2058578097, 2058578116, 2058578116, 2058578110, 2058578118, 2058578099, 2058578111, 2058578106, 2058578109, 2058578101, 2058578093,
    2058578077, 2058578053, 2058578061, 2058578098, 2058578050, 2058578086, 2058578104, 2058578098, 2058578113, 2058578102, 2058578065, 2058578077, 2058578082, 2058578044, 2058578050, 2058578085,
    2058578117, 2058578045, 2058578117, 2058578113, 2058578082, 2058578051, 2058578110, 2058578103, 2058578096, 2058578069, 2058578052, 2058578114, 2058578046, 2058578044, 2058578047, 2058578108,
    2058578083, 2058578075, 2058578077, 2058578069, 2058578050, 2058578101, 2058578063, 2058578082, 2058578052, 2058578108, 2058578106, 2058578109, 2058578112, 2058578062, 2058578071, 2058578051,
    2058578047, 2058578097, 2058578062, 2058578100, 2058578048, 2058578080, 2058578080, 2058578077, 2058578047, 2058578048, 2058578096, 2058578100, 2058578118, 2058578105, 2058578096, 2058578072,
    2058578085, 2058578084, 2058578061, 2058578114, 2058578044, 2058578049, 2058578053, 2058578093, 2058578064, 2058578049, 2058578083, 2058578069, 2058578073, 2058578104, 2058578080, 2058578098,
    2058578103, 2058578093, 2058578049, 2058578044, 2058578099, 2058578094, 2058578070, 2058578103, 2058578070, 2058578062, 2058578078, 2058578102, 2058578104, 2058578109, 2058578068, 2058578067,
    2058578108, 2058578108, 2058578076, 2058578086, 2058578053, 2058578104, 2058578093, 2058578070, 2058578105, 2058578110, 2058578094, 2058578112, 2058578086, 2058578049, 2058578101, 2058578086,
    2058578108, 2058578071, 2058578095, 2058578079, 2058578097, 2058578116, 2058578111, 2058578046, 2058578103, 2058578071, 2058578067, 2058578063, 2058578096, 2058578048, 2058578079, 2058578103,
    2058578068, 2058578114, 2058578079, 2058578072, 2058578102, 2058578115, 2058578053, 2058578047, 2058578084, 2058578046, 2058578110, 2058578044, 2058578108, 2058578101, 2058578078, 2058578073,
    2058578086, 2058578049, 2058578107, 2058578069, 2058578077, 2058578086, 2058578079, 2058578110, 2058578048, 2058578116, 2058578101, 2058578108, 2058578081, 2058578093, 2058578113, 2058578065,
    2058578045, 2058578080, 2058578109, 2058578075, 2058578097, 2058578071, 2058578049, 2058578053, 2058578078, 2058578050, 2058578075, 2058578067, 2058578083, 2058578061, 2058578116, 2058578116,
    2058578075, 2058578093, 2058578116, 2058578100, 2058578093, 2058578052, 2058578085, 2058578047, 2058578095, 2058578081, 2058578045, 2058578044, 2058578101, 2058578097, 2058578110, 2058578115,
    2058578096, 2058578069, 2058578053, 2058578050, 2058578112, 2058578085, 2058578104, 2058578082, 2058578073, 2058578099, 2058578081, 2058578045, 2058578079, 2058578071, 2058578080, 2058578047,
    2058578113, 2058578076, 2058578082, 2058578117, 2058578086, 2058578046, 2058578099, 2058578068, 2058578074, 2058578108, 2058578064, 2058578077, 2058578115, 2058578066, 2058578074, 2058578104,
    2058578082, 2058578115, 2058578117, 2058578082, 2058578117, 2058578048, 2058578053, 2058578107, 2058578079, 2058578116, 2058578081, 2058578086, 2058578064, 2058577996,
]

BLOCK = [12, 5144, 9544, 14288, 37116, 657956, 751472, 763804, 911144, 1170520]
BLOBSIZE = [4844, 1268, 4730, 22816, 620000, 93501, 12320, 147328, 259364, 21032]
PLAYER_BYTES = BLOBSIZE[4]
CREATED_BYTES = BLOBSIZE[3]
_XOR_C = 0x7AB3684C


def _cipher(buf: bytearray, enc: bool) -> None:
    cipher_blocks(buf, enc, BLOCK, BLOBSIZE, KEY, _XOR_C, _XOR_C)


def _sums(buf: bytes | bytearray) -> list[int]:
    return block_sums(buf, BLOCK, BLOBSIZE)


def load(path: str):
    with open(path, "rb") as f:
        buf = bytearray(f.read())
    if len(buf) != FILESIZE:
        raise NotAnOptionFile(f"{path}: {len(buf):,} bytes, not a PC PES 6 option file ({FILESIZE:,})")
    if buf[SIG_OFF:SIG_OFF + 4] != b"\xc3\xb0\x05\xfa":
        raise NotAnOptionFile(f"{path}: no PES 6 option-file signature at {SIG_OFF:#x}")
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
    ("Attack", 7, 0, 127), ("Defence", 8, 0, 127), ("Balance", 9, 0, 127),
    ("Stamina", 10, 0, 127), ("Speed", 11, 0, 127), ("Acceleration", 12, 0, 127),
    ("Response", 13, 0, 127), ("Agility", 14, 0, 127), ("Dribble Accuracy", 15, 0, 127),
    ("Dribble Speed", 16, 0, 127), ("Short Pass Accuracy", 17, 0, 127),
    ("Short Pass Speed", 18, 0, 127), ("Long Pass Accuracy", 19, 0, 127),
    ("Long Pass Speed", 20, 0, 127), ("Shot Accuracy", 21, 0, 127),
    ("Shot Power", 22, 0, 127), ("Shot Technique", 23, 0, 127), ("Free Kick", 24, 0, 127),
    ("Curling", 25, 0, 127), ("Heading", 26, 0, 127), ("Jump", 27, 0, 127),
    ("Team Work", 28, 0, 127), ("Technique", 29, 0, 127), ("Aggression", 30, 0, 127),
    ("Mentality", 31, 0, 127), ("GK Ability", 32, 0, 127),
)
_BIO = (
    ("Height", 41, 0, 63, 148), ("Weight", 41, 8, 127, 0), ("Age", 65, 9, 31, 15),
    ("Nationality", 65, 0, 127, 0), ("Condition", 33, 8, 7, 1), ("Consistency", 33, 0, 7, 1),
    ("Weak Foot Accuracy", 33, 11, 7, 1), ("Weak Foot Frequency", 33, 3, 7, 1),
    ("Injury Tolerance", 33, 6, 3, 0), ("Position", 6, 4, 15, 0), ("Foot", 5, 0, 1, 0),
    ("Playing Style", 6, 0, 3, 1),
)
_SPECIALS = (
    ("Dribbling", 21, 7), ("Tactical Dribble", 21, 15), ("Positioning", 23, 7), ("Reaction", 23, 15),
    ("Playmaking", 25, 7), ("Passing", 25, 15), ("Scoring", 27, 7), ("1-1 Scoring", 27, 15),
    ("Post Player", 29, 7), ("Lines", 29, 15), ("Middle Shooting", 31, 7), ("Side", 31, 15),
    ("Centre", 19, 15), ("Penalties", 19, 7), ("1-Touch Pass", 35, 0), ("Outside", 35, 1),
    ("Marking", 35, 2), ("Sliding Tackle", 35, 3), ("Covering", 35, 4), ("D-Line Control", 35, 5),
    ("Penalty Stopper", 35, 6), ("1-on-1 Stopper", 35, 7), ("Long Throw", 37, 7),
)

ABILITIES = tuple(label for label, _o, _s, _m in _STATS)
SKILLS = tuple(label for label, _o, _s in _SPECIALS)
COM_STYLES = ()
STYLE_NAMES = None

POSITION_NAMES = ("GK", "?", "CWP", "CBT", "SB", "DM", "WB", "CM", "SM", "AM", "WG", "SS", "CF")
NATION_NAMES = (
    "Austria", "Belgium", "Bulgaria", "Croatia",
    "Czech Republic", "Denmark", "England", "Finland",
    "France", "Germany", "Greece", "Hungary",
    "Ireland", "Italy", "Latvia", "Netherlands",
    "Northern Ireland", "Norway", "Poland", "Portugal",
    "Romania", "Russia", "Scotland", "Serbia and Montenegro",
    "Slovakia", "Slovenia", "Spain", "Sweden",
    "Switzerland", "Turkey", "Ukraine", "Wales",
    "Angola", "Cameroon", "Cote d'Ivoire", "Ghana",
    "Nigeria", "South Africa", "Togo", "Tunisia",
    "Costa Rica", "Mexico", "Trinidad and Tobago", "United States",
    "Argentina", "Brazil", "Chile", "Colombia",
    "Ecuador", "Paraguay", "Peru", "Uruguay",
    "Iran", "Japan", "Saudi Arabia", "South Korea",
    "Australia", "Bosnia and Herzegovina", "Estonia", "Israel",
    "Honduras", "Jamaica", "Panama", "Bolivia",
    "Venezuela", "China", "Uzbekistan", "Albania",
    "Cyprus", "Iceland", "Macedonia", "Armenia",
    "Belarus", "Georgia", "Liechtenstein", "Lithuania",
    "Algeria", "Benin", "Burkina Faso", "Cape Verde",
    "Congo", "DR Congo", "Egypt", "Equatorial Guinea",
    "Gabon", "Gambia", "Guinea", "Guinea-Bissau",
    "Kenya", "Liberia", "Libya", "Mali",
    "Morocco", "Mozambique", "Senegal", "Sierra Leone",
    "Zambia", "Zimbabwe", "Canada", "Grenada",
    "Guadeloupe", "Martinique", "Netherlands Antilles", "Oman",
    "New Zealand", "Free Nationality",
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
CLUB_REC = 88
CLUBS = 140
FIRST_CLUB = 73
SQUAD_BLOCK = BLOCK[5]


def club_name(data: bytes | bytearray, c: int) -> str:
    return classic_club_name(data, CLUB_BLOCK, CLUB_REC, c)


def squad(data: bytes | bytearray, team: int):
    return classic_squad(data, SQUAD_BLOCK, 9774, 1679, team - FIRST_CLUB)


def team_blob(data: bytes | bytearray) -> bytes:
    out = bytearray()
    for c in range(CLUBS):
        name = club_name(data, c).encode("utf-8")[:TEAM_REC - 2]
        out += struct.pack("<H", FIRST_CLUB + c) + name + b"\x00" * (TEAM_REC - 2 - len(name))
    return bytes(out)


def assignment_blob(data: bytes | bytearray) -> bytes:
    out = bytearray()
    for team in range(FIRST_CLUB, FIRST_CLUB + CLUBS):
        ids, numbers = squad(data, team)
        for pid, number in zip(ids, numbers):
            if pid in (0, 0xFFFF) or number is None:
                continue
            out += struct.pack("<HHB", pid, team, min(number, 255)) + b"\x00"
    return bytes(out)


def backup_file(path: str, backup_dir: str | None, tag: str = "Player"):
    return _backups.backup_whole_file(path, backup_dir, "pes6", tag=tag, ext=".bin", subdir=True)


def backup_list(backup_dir: str) -> list[str]:
    return _backups.backup_list(backup_dir, vintage="pes6", subdir=True)


def restore_backup(base: str) -> dict:
    return _backups.restore_backup(base)


class Cpk:
    def __init__(self, path: str):
        self.path = path
        size = os.path.getsize(path)
        if size != FILESIZE:
            raise NotAnOptionFile(f"{path}: {size:,} bytes, not a PC PES 6 option file ({FILESIZE:,})")
        self.data, self.bad_sums = load(path)

    def __str__(self) -> str:
        return f"{os.path.basename(self.path)} (PES 6 option file)"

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
            raise KeyError(f"a PES 6 option file edits players only: {stem}")
        want = PLAYER_BYTES + CREATED_BYTES
        if len(payload) != want:
            raise ValueError(f"player payload is {len(payload):,} bytes, expected {want:,}")
        backup_file(self.path, backup_dir, "Player")
        self.data[BLOCK[4]:BLOCK[4] + PLAYER_BYTES] = payload[:PLAYER_BYTES]
        self.data[BLOCK[3]:BLOCK[3] + CREATED_BYTES] = payload[PLAYER_BYTES:]
        save(self.data, self.path)


GAME_DIRS = (
    "~/Games/PES 6 Gladiator Patch 2008-09",
    "~/Games/Pro Evolution Soccer 6",
    "~/Games/PES 6*",
    "~/Games/*",
    "~/.wine/drive_c/Program Files*/Pro Evolution Soccer 6",
    "~/.local/share/wineprefixes/*/drive_c/Program Files*/Pro Evolution Soccer 6",
    "~/.steam/steam/steamapps/common/Pro Evolution Soccer 6",
    "~/.local/share/Steam/steamapps/common/Pro Evolution Soccer 6",
)
LIVE_FILES = (
    "~/Documents/GP89OF/Pro Evolution Soccer 6/save/folder1/" + OPT_NAME,
    "~/Documents/KONAMI/Pro Evolution Soccer 6/save/folder1/" + OPT_NAME,
)


def is_pes6_dir(path: str) -> bool:
    if not path:
        return False
    try:
        names = {n.lower() for n in os.listdir(path)}
    except OSError:
        return False
    return "pes6.exe" in names


def find_game_dir() -> str:
    env = os.environ.get("PES6_DIR")
    for pattern in ([env] if env else []) + [os.path.expanduser(p) for p in GAME_DIRS]:
        for path in glob.glob(pattern) if ("*" in pattern or "?" in pattern) else [pattern]:
            if is_pes6_dir(path):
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
            os.path.join(folder, "Pro Evolution Soccer 6", "save", "folder1", OPT_NAME),
        )
        if os.path.isfile(p)
    ]
    if is_pes6_dir(folder) or is_pes6_dir(os.path.dirname(folder)):
        return live_option_file() or (here[0] if here else "")
    return here[0] if here else ""


def database_cpks(folder: str) -> list[str]:
    found = option_file(folder)
    return [found] if found else []
