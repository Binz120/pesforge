"""PES 2019 database: read and write tables inside dt10_x64.cpk / dt80_*_x64.cpk."""

from __future__ import annotations

import glob
import os
import struct

from pesforge.core import backups as _backups
from pesforge.core.bitfields import bit_get, bit_set, decode_utf8_slot, encode_utf8_slot
from pesforge.core.cpk import LEAD, WesysCpk
from pesforge.core.wesys import wesys_pack, wesys_unpack
from pesforge.formats._common import PidIndexMixin, mounted_packs

REC = 188
ID_OFF = 4
NAME_OFFS = {"japanese": 48, "shirt": 94, "full": 140}
NAME_LEN = 45
PREFIX = b"\x04\x10\x81"

POSITION_NAMES = (
    "GK", "CB", "LB", "RB", "DMF", "CMF", "LMF", "RMF",
    "AMF", "LWF", "RWF", "SS", "CF",
)

PRIMARY_POSITION = 266
POSITION_FLAGS = {
    "GK": 190, "CB": 302, "LB": 158, "RB": 310, "DMF": 254, "CMF": 288, "LMF": 298,
    "RMF": 292, "AMF": 296, "LWF": 308, "RWF": 312, "SS": 316, "CF": 304,
}

ABILITIES = {
    "Attacking Prowess": 224,
    "Ball Control": 134,
    "Dribbling": 204,
    "Low Pass": 111,
    "Lofted Pass": 248,
    "Finishing": 242,
    "Header": 140,
    "Place Kicking": 90,
    "Swerve": 184,
    "Speed": 160,
    "Explosive Power": 198,
    "Kicking Power": 210,
    "Jump": 146,
    "Physical Contact": 236,
    "Unwavering Balance": 230,
    "Stamina": 192,
    "Defensive Prowess": 128,
    "Ball Winning": 166,
    "Goalkeeping": 178,
    "GK Catch": 216,
    "Clearing": 117,
    "Reflexes": 172,
    "Coverage": 152,
}
ABILITY_ADD = 40
ABILITY_WIDTH = 6

FIELD_BY_LABEL = {label: (bit, ABILITY_WIDTH, ABILITY_ADD) for label, bit in ABILITIES.items()}
FIELD_BY_LABEL["Position"] = (PRIMARY_POSITION, 4, 0)
for _pos, _bit in POSITION_FLAGS.items():
    FIELD_BY_LABEL[f"Play {_pos}"] = (_bit, 2, 0)

BIO_FIELDS = {
    "Nationality": (73, 9, 0),
    "Nationality 2": (64, 9, 0),
    "Height": (82, 8, 100),
    "Weight": (104, 7, 30),
    "Age": (256, 5, 15),
    "Playing Style": (123, 5, 0),
    "Form": (270, 3, 1),
    "Weak Foot Usage": (285, 2, 1),
    "Weak Foot Accuracy": (294, 2, 1),
    "Injury Resistance": (290, 2, 1),
    "Reputation": (282, 3, 1),
    "Playing Attitude": (222, 2, 1),
    "Foot": (351, 1, 0),
    "Corner Kicks": (273, 3, 1),
    "Free Kicks": (262, 4, 1),
    "Penalty Kick": (306, 2, 1),
}
FIELD_BY_LABEL.update(BIO_FIELDS)

STYLE_NAMES = (
    "None", "Goal Poacher", "Dummy Runner", "Fox in the Box", "Prolific Winger",
    "Classic No. 10", "Hole Player", "Box-to-Box", "Anchor Man", "The Destroyer",
    "Extra Frontman", "Offensive Full-back", "Defensive Full-back", "Target Man",
    "Creative Playmaker", "Build Up", "Offensive Goalkeeper",
    "Defensive Goalkeeper", "Roaming Flank", "Cross Specialist", "Orchestrator",
    "Full-back Finisher",
)

COM_STYLES = {
    "Trickster": 327,
    "Mazing Run": 368,
    "Speeding Bullet": 362,
    "Incisive Run": 347,
    "Long Ball Expert": 366,
    "Early Cross": 320,
    "Long Ranger": 356,
}
SKILLS = {
    "Scissors Feint": 355,
    "Double Touch": 359,
    "Flip Flap": 324,
    "Marseille Turn": 335,
    "Sombrero": 321,
    "Cross Over Turn": 287,
    "Cut Behind & Turn": 365,
    "Scotch Move": 361,
    "Step On Skill Control": 363,
    "Heading": 333,
    "Long Range Drive": 364,
    "Chip Shot Control": 343,
    "Knuckle Shot": 350,
    "Dipping Shots": 332,
    "Rising Shots": 337,
    "Acrobatic Finishing": 360,
    "Heel Trick": 342,
    "First-time Shot": 348,
    "One-touch Pass": 344,
    "Weighted Pass": 323,
    "Pinpoint Crossing": 322,
    "Outside Curler": 331,
    "Rabona": 352,
    "No Look Pass": 349,
    "Low Lofted Pass": 326,
    "GK Low Punt": 328,
    "GK High Punt": 334,
    "Long Throw": 357,
    "GK Long Throw": 358,
    "Penalty Specialist": 338,
    "GK Penalty Saver": 339,
    "Gamesmanship": 329,
    "Man Marking": 341,
    "Track Back": 354,
    "Interception": 340,
    "Acrobatic Clear": 367,
    "Captaincy": 330,
    "Super-sub": 353,
    "Fighting Spirit": 325,
}
MARKERS = {"Legend": 345, "Hand": 346, "Ballon d'Or": 336}
FLAG_FIELDS = dict(
    {f"Style: {name}": (bit, 1, 0) for name, bit in COM_STYLES.items()},
    **{f"Skill: {name}": (bit, 1, 0) for name, bit in SKILLS.items()},
    **{name: (bit, 1, 0) for name, bit in MARKERS.items()},
)
FIELD_BY_LABEL.update(FLAG_FIELDS)

PLAYER_STEMS = ("Player", "Player1", "Player2", "Player3", "Player4", "Player5", "Player6")
TEAM_STEMS = ("Team", "Team1", "Team2", "Team3", "Team4", "Team5", "Team6")
COACH_STEMS = ("Coach", "Coach1", "Coach2", "Coach3", "Coach4", "Coach5", "Coach6")
ASSIGN_STEMS = (
    "PlayerAssignment", "PlayerAssignment1", "PlayerAssignment2",
    "PlayerAssignment3", "PlayerAssignment4", "PlayerAssignment5", "PlayerAssignment6",
)
STADIUM_STEMS = ("Stadium",)


def encode_name(text: str, slot: int = NAME_LEN) -> bytes:
    return encode_utf8_slot(text, slot)


def wesys_payload(records: bytes | bytearray, prefix: bytes = PREFIX) -> bytes:
    return wesys_pack(records, prefix)


def wesys_records(payload: bytes | bytearray) -> bytes:
    return wesys_unpack(payload)


class PlayerTable(PidIndexMixin):
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % REC:
            raise ValueError(f"player table is not a multiple of {REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + REC]) for i in range(0, len(raw), REC)]

    def __len__(self) -> int:
        return len(self.records)

    def pid(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], ID_OFF)[0]

    def _slot(self, i: int, name: str) -> str:
        off = NAME_OFFS[name]
        return decode_utf8_slot(self.records[i][off:off + NAME_LEN])

    def name(self, i: int) -> str:
        return self._slot(i, "full")

    def shirt(self, i: int) -> str:
        return self._slot(i, "shirt")

    def japanese(self, i: int) -> str:
        return self._slot(i, "japanese")

    def set_name(self, i: int, full: str | None = None, shirt: str | None = None, japanese: str | None = None) -> None:
        rec = self.records[i]
        for name, value in (("full", full), ("shirt", shirt), ("japanese", japanese)):
            if value is None:
                continue
            off = NAME_OFFS[name]
            rec[off:off + NAME_LEN] = encode_name(value)

    def get(self, i: int, label: str) -> int:
        bit, width, add = FIELD_BY_LABEL[label]
        return bit_get(self.records[i], bit, width, add)

    def set(self, i: int, label: str, value: int) -> None:
        bit, width, add = FIELD_BY_LABEL[label]
        lo, hi = add, add + (1 << width) - 1
        bit_set(self.records[i], bit, width, add, max(lo, min(hi, int(value))))

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            return self.find_by_pid(int(needle))
        low = needle.lower()
        return [
            i for i in range(len(self.records))
            if low in self.name(i).lower() or low in self.shirt(i).lower()
        ]

    def skills(self):
        return FLAG_FIELDS

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


def backup_regions(cpk_path: str, regions, backup_dir: str | None, tag: str):
    return _backups.backup_regions(cpk_path, regions, backup_dir, tag, "pes2019")


def backup_list(backup_dir: str) -> list[str]:
    return _backups.backup_list(backup_dir, vintage="pes2019", subdir=True)


def restore_backup(base: str) -> dict:
    return _backups.restore_backup(base)


class Cpk2019(WesysCpk):
    def __init__(self, path: str):
        super().__init__(path, player_table_cls=PlayerTable, backup_fn=backup_regions)


Cpk = Cpk2019

TEAM_REC = 1468
TEAM_COACH_ID = 0
TEAM_ID = 8
TEAM_STADIUM_ID = 60
TEAM_NAME_SLOTS = {"japanese": 24, "full": 234, "short": 1398}
TEAM_NAME_LEN = 70


class TeamTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % TEAM_REC:
            raise ValueError(f"team table is not a multiple of {TEAM_REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + TEAM_REC]) for i in range(0, len(raw), TEAM_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def id(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], TEAM_ID)[0]

    def coach_id(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], TEAM_COACH_ID)[0]

    def stadium_id(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], TEAM_STADIUM_ID)[0]

    def set_coach_id(self, i: int, coach_id: int) -> None:
        struct.pack_into("<I", self.records[i], TEAM_COACH_ID, int(coach_id))

    def set_stadium_id(self, i: int, stadium_id: int) -> None:
        struct.pack_into("<H", self.records[i], TEAM_STADIUM_ID, int(stadium_id))

    def _slot(self, i: int, off: int) -> str:
        return decode_utf8_slot(self.records[i][off:off + TEAM_NAME_LEN])

    def name(self, i: int) -> str:
        return self._slot(i, TEAM_NAME_SLOTS["full"])

    def japanese(self, i: int) -> str:
        return self._slot(i, TEAM_NAME_SLOTS["japanese"])

    def short(self, i: int) -> str:
        return self._slot(i, TEAM_NAME_SLOTS["short"])

    def set_names(self, i: int, full: str | None = None, japanese: str | None = None, short: str | None = None) -> None:
        rec = self.records[i]
        for key, value in (("full", full), ("japanese", japanese), ("short", short)):
            if value is None:
                continue
            off = TEAM_NAME_SLOTS[key]
            rec[off:off + TEAM_NAME_LEN] = encode_name(value, TEAM_NAME_LEN)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            tid = int(needle)
            return [i for i in range(len(self.records)) if self.id(i) == tid]
        low = needle.lower()
        return [i for i in range(len(self.records)) if low in self.name(i).lower()]

    def by_id(self) -> dict[int, int]:
        return {self.id(i): i for i in range(len(self.records))}

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


COACH_REC = 100
COACH_ID = 0
COACH_NAME_OFF = 54
COACH_JAPANESE_OFF = 8
COACH_NAME_LEN = 45
COACH_COUNTRY = (32, 9, 0)
COACH_ADAPTABILITY = (41, 7, 40)


class CoachTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % COACH_REC:
            raise ValueError(f"coach table is not a multiple of {COACH_REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + COACH_REC]) for i in range(0, len(raw), COACH_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def id(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], COACH_ID)[0]

    def _slot(self, i: int, off: int) -> str:
        return decode_utf8_slot(self.records[i][off:off + COACH_NAME_LEN])

    def name(self, i: int) -> str:
        return self._slot(i, COACH_NAME_OFF)

    def japanese(self, i: int) -> str:
        return self._slot(i, COACH_JAPANESE_OFF)

    def country(self, i: int) -> int:
        return bit_get(self.records[i], *COACH_COUNTRY)

    def adaptability(self, i: int) -> int:
        return bit_get(self.records[i], *COACH_ADAPTABILITY)

    def set_names(self, i: int, name: str | None = None, japanese: str | None = None) -> None:
        rec = self.records[i]
        for off, value in ((COACH_NAME_OFF, name), (COACH_JAPANESE_OFF, japanese)):
            if value is None:
                continue
            rec[off:off + COACH_NAME_LEN] = encode_name(value, COACH_NAME_LEN)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            cid = int(needle)
            return [i for i in range(len(self.records)) if self.id(i) == cid]
        low = needle.lower()
        return [i for i in range(len(self.records)) if low in self.name(i).lower()]

    def by_id(self) -> dict[int, int]:
        return {self.id(i): i for i in range(len(self.records))}

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


ASSIGN_REC = 16
ASSIGN_PLAYER = 4
ASSIGN_TEAM = 8
ASSIGN_NUMBER = 12


class AssignmentTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % ASSIGN_REC:
            raise ValueError(f"assignment table is not a multiple of {ASSIGN_REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + ASSIGN_REC]) for i in range(0, len(raw), ASSIGN_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def player(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], ASSIGN_PLAYER)[0]

    def team(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], ASSIGN_TEAM)[0]

    def number(self, i: int) -> int:
        return self.records[i][ASSIGN_NUMBER] + 1

    def set_number(self, i: int, value: int) -> None:
        self.records[i][ASSIGN_NUMBER] = max(0, min(255, int(value) - 1))

    def set_team(self, i: int, team_id: int) -> None:
        struct.pack_into("<I", self.records[i], ASSIGN_TEAM, int(team_id))

    def find(self, pid: int) -> list[int]:
        pid = int(pid)
        return [i for i in range(len(self.records)) if self.player(i) == pid]

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


STADIUM_REC = 392
STADIUM_ID = 4
STADIUM_JAPANESE_OFF = 8
STADIUM_NAME_OFF = 189
STADIUM_IDSTRING_OFF = 370


class StadiumTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % STADIUM_REC:
            raise ValueError(f"stadium table is not a multiple of {STADIUM_REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + STADIUM_REC]) for i in range(0, len(raw), STADIUM_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def id(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], STADIUM_ID)[0]

    def _slot(self, i: int, off: int, length: int) -> str:
        return decode_utf8_slot(self.records[i][off:off + length])

    def name(self, i: int) -> str:
        return self._slot(i, STADIUM_NAME_OFF, 80)

    def japanese(self, i: int) -> str:
        return self._slot(i, STADIUM_JAPANESE_OFF, 80)

    def id_string(self, i: int) -> str:
        return self._slot(i, STADIUM_IDSTRING_OFF, 20)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            sid = int(needle)
            return [i for i in range(len(self.records)) if self.id(i) == sid]
        low = needle.lower()
        return [
            i for i in range(len(self.records))
            if low in self.name(i).lower()
            or low in self.japanese(i).lower()
            or low in self.id_string(i).lower()
        ]

    def names(self) -> list[str]:
        return [self.name(i) for i in range(len(self.records))]

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


GAME_DIRS = (
    "~/Games/Pro Evolution Soccer 2019",
    "~/.wine/drive_c/Program Files (x86)/Pro Evolution Soccer 2019",
    "~/.wine/drive_c/Program Files/Pro Evolution Soccer 2019",
    "~/.local/share/wineprefixes/*/drive_c/Program Files*/Pro Evolution Soccer 2019",
    "~/.steam/steam/steamapps/common/Pro Evolution Soccer 2019",
    "~/.local/share/Steam/steamapps/common/Pro Evolution Soccer 2019",
)


def is_2019_dir(path: str) -> bool:
    return bool(path) and os.path.isfile(os.path.join(path, "Data", "dt10_x64.cpk"))


def find_game_dir() -> str:
    env = os.environ.get("PES2019_DIR")
    candidates = ([env] if env else []) + [os.path.expanduser(p) for p in GAME_DIRS]
    for candidate in candidates:
        for path in glob.glob(candidate):
            if is_2019_dir(path):
                return path
    return ""


def database_cpks(game_dir: str) -> list[str]:
    out: list[str] = []
    base = os.path.join(game_dir, "Data", "dt10_x64.cpk")
    if os.path.isfile(base):
        out.append(base)
    for name in mounted_packs(game_dir):
        out.append(os.path.join(game_dir, "download", name))
    return out


def open_players(paths: list[str]):
    out = []
    for path in paths:
        db = Cpk2019(path)
        for stem in PLAYER_STEMS:
            if db.entry(stem):
                out.append((path, stem, db.read_table(stem)))
    return out
