"""PES 2015 database: read and write tables inside dt10.cpk / dt80_*.cpk."""

from __future__ import annotations

import glob
import os
import struct

from pesforge.core import backups as _backups
from pesforge.core.bitfields import bit_get, bit_set, decode_utf8_slot, encode_utf8_slot
from pesforge.core.cpk import LEAD, WesysCpk
from pesforge.core.wesys import wesys_pack, wesys_unpack
from pesforge.formats._common import PidIndexMixin, mounted_packs

REC = 180
ID_OFF = 0
NAME_OFFS = {"japanese": 0x28, "shirt": 0x56, "full": 0x84}
NAME_LEN = 46
PREFIX = b"\x00\x10\x81"

PRIMARY_POSITION = 0xCF
POSITION_NAMES = (
    "GK", "CB", "LB", "RB", "DMF", "CMF", "LMF", "RMF",
    "AMF", "LWF", "RWF", "SS", "CF",
)

ABILITIES = {
    "Place Kicking": 0x47,
    "Low Pass": 0x4D,
    "Defensive Prowess": 0x53,
    "Ball Control": 0x59,
    "Header": 0x60,
    "Jump": 0x66,
    "Speed": 0x6C,
    "Ball Winning": 0x72,
    "Saving": 0x78,
    "Goalkeeping": 0x80,
    "Swerve": 0x86,
    "Stamina": 0x8C,
    "Explosive Power": 0x92,
    "Dribbling": 0x98,
    "Kicking Power": 0xA0,
    "Attacking Prowess": 0xA6,
    "Body Balance": 0xAC,
    "Finishing": 0xB2,
    "Lofted Pass": 0xB8,
}
ABILITY_ADD = 40
ABILITY_WIDTH = 6

FIELD_BY_LABEL = {label: (bit, ABILITY_WIDTH, ABILITY_ADD) for label, bit in ABILITIES.items()}
FIELD_BY_LABEL["Position"] = (PRIMARY_POSITION, 4, 0)

BIO_FIELDS = {
    "Nationality": (32, 8, 0),
    "Height": (50, 7, 132),
    "Weight": (57, 7, 30),
    "Age": (192, 6, 15),
    "Playing Style": (198, 5, 0),
    "Form": (211, 3, 1),
    "Weak Foot Usage": (233, 2, 1),
    "Injury Resistance": (237, 2, 1),
    "Weak Foot Accuracy": (241, 2, 1),
    "Foot": (279, 1, 0),
}

SKILLS = {
    "Flip Flap": 264,
    "Fighting Spirit": 265,
    "Low Punt Trajectory": 267,
    "Captaincy": 268,
    "Outside Curler": 269,
    "Acrobatic Finishing": 270,
    "Marseille Turn": 271,
    "Man Marking": 272,
    "One-touch Pass": 273,
    "First-time Shot": 277,
    "Knuckle Shot": 278,
    "Super-sub": 280,
    "Scissors Feint": 282,
    "Long Throw": 283,
    "Weighted Pass": 284,
    "GK Long Throw": 285,
    "Scotch Move": 286,
    "Long Range Drive": 288,
    "Cut Behind & Turn": 289,
    "Track Back": 281,
}
COM_STYLES = {
    "Trickster": 266,
    "Long Ranger": 274,
    "Incisive Run": 276,
    "Speeding Bullet": 287,
    "Long Ball Expert": 290,
    "Mazing Run": 291,
    "Early Cross": 95,
}
FLAG_FIELDS = dict(
    {f"Skill: {name}": (bit, 1, 0) for name, bit in SKILLS.items()},
    **{f"Style: {name}": (bit, 1, 0) for name, bit in COM_STYLES.items()},
)

FIELD_BY_LABEL.update(BIO_FIELDS)
FIELD_BY_LABEL.update(FLAG_FIELDS)

PLAYER_STEMS = ("Player", "Player1", "Player2", "Player3", "Player4", "Player5", "Player6")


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

    def skills(self, i: int) -> list[str]:
        return [label for label in FLAG_FIELDS if self.get(i, label)]

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


def backup_regions(cpk_path: str, regions, backup_dir: str | None, tag: str):
    return _backups.backup_regions(cpk_path, regions, backup_dir, tag, "pes2015")


def backup_list(backup_dir: str) -> list[str]:
    return _backups.backup_list(backup_dir, vintage="pes2015", subdir=True)


def restore_backup(base: str) -> dict:
    return _backups.restore_backup(base)


class Cpk2015(WesysCpk):
    def __init__(self, path: str):
        super().__init__(path, player_table_cls=PlayerTable, backup_fn=backup_regions)


Cpk = Cpk2015

TEAM_REC = 700
TEAM_ALT_ID = 0
TEAM_KIND = 2
TEAM_ID = 8
TEAM_NAME_SLOTS = {"japanese": 24, "code": 48, "full": 234, "full2": 304, "short": 654}
TEAM_STEMS = ("Team", "Team1", "Team2", "Team3", "Team4", "Team5", "Team6")


class TeamTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) % TEAM_REC:
            raise ValueError(f"team table is not a multiple of {TEAM_REC}: {len(raw)} bytes")
        self.prefix = prefix
        self.records = [bytearray(raw[i:i + TEAM_REC]) for i in range(0, len(raw), TEAM_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def id(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], TEAM_ID)[0]

    def alt_id(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], TEAM_ALT_ID)[0]

    def kind(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], TEAM_KIND)[0]

    def _slot(self, i: int, name: str) -> str:
        off = TEAM_NAME_SLOTS[name]
        return decode_utf8_slot(self.records[i][off:off + NAME_LEN])

    def name(self, i: int) -> str:
        return self._slot(i, "full") or self._slot(i, "full2")

    def short(self, i: int) -> str:
        return self._slot(i, "short")

    def japanese(self, i: int) -> str:
        return self._slot(i, "japanese")

    def code(self, i: int) -> str:
        return self._slot(i, "code")

    def set_names(self, i: int, full: str | None = None, short: str | None = None, japanese: str | None = None, code: str | None = None) -> None:
        rec = self.records[i]
        if full is not None:
            for off in (TEAM_NAME_SLOTS["full"], TEAM_NAME_SLOTS["full2"]):
                rec[off:off + NAME_LEN] = encode_name(full)
        for name, value in (("short", short), ("japanese", japanese), ("code", code)):
            if value is None:
                continue
            off = TEAM_NAME_SLOTS[name]
            rec[off:off + NAME_LEN] = encode_name(value)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        low = needle.lower()
        if needle.isdigit():
            want = int(needle)
            rows = [i for i in range(len(self.records)) if self.id(i) == want]
            if rows:
                return rows
            return [i for i in range(len(self.records)) if self.alt_id(i) == want]
        return [
            i for i in range(len(self.records))
            if low in self.name(i).lower() or low in self.short(i).lower()
        ]

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


COACH_REC = 108
COACH_ID = 0
COACH_JP = 16
COACH_NAME = 62
COACH_STEMS = ("Coach", "Coach1", "Coach2", "Coach3", "Coach4", "Coach5", "Coach6")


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
        return decode_utf8_slot(self.records[i][off:off + NAME_LEN])

    def name(self, i: int) -> str:
        return self._slot(i, COACH_NAME)

    def japanese(self, i: int) -> str:
        return self._slot(i, COACH_JP)

    def set_names(self, i: int, name: str | None = None, japanese: str | None = None) -> None:
        rec = self.records[i]
        for off, value in ((COACH_NAME, name), (COACH_JP, japanese)):
            if value is not None:
                rec[off:off + NAME_LEN] = encode_name(value)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            cid = int(needle)
            return [i for i in range(len(self.records)) if self.id(i) == cid]
        low = needle.lower()
        return [i for i in range(len(self.records)) if low in self.name(i).lower()]

    def to_payload(self) -> bytes:
        return wesys_payload(b"".join(bytes(r) for r in self.records), self.prefix)


ASSIGN_LEAD = 4
ASSIGN_REC = 16
ASSIGN_TRAIL = 12
ASSIGN_NUMBER_MASK = 0x7F
ASSIGN_STEMS = (
    "PlayerAssignment", "PlayerAssignment1", "PlayerAssignment2",
    "PlayerAssignment3", "PlayerAssignment4", "PlayerAssignment5", "PlayerAssignment6",
)


class AssignmentTable:
    def __init__(self, raw: bytes, prefix: bytes = PREFIX):
        if len(raw) < ASSIGN_LEAD + ASSIGN_TRAIL or (len(raw) - ASSIGN_LEAD - ASSIGN_TRAIL) % ASSIGN_REC:
            raise ValueError(f"assignment table has an odd shape: {len(raw)} bytes")
        self.prefix = prefix
        self.lead = raw[:ASSIGN_LEAD]
        self.trailer = raw[len(raw) - ASSIGN_TRAIL:]
        body = raw[ASSIGN_LEAD:len(raw) - ASSIGN_TRAIL]
        self.records = [bytearray(body[i:i + ASSIGN_REC]) for i in range(0, len(body), ASSIGN_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def player(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], 0)[0]

    def team(self, i: int) -> int:
        return struct.unpack_from("<I", self.records[i], 4)[0]

    def number(self, i: int) -> int:
        return self.records[i][8] & ASSIGN_NUMBER_MASK

    def set_number(self, i: int, value: int) -> None:
        if not 0 <= int(value) <= ASSIGN_NUMBER_MASK:
            raise ValueError(f"squad number out of range: {value}")
        rec = self.records[i]
        rec[8] = (rec[8] & ~ASSIGN_NUMBER_MASK) | int(value)

    def set_team(self, i: int, team_id: int) -> None:
        struct.pack_into("<I", self.records[i], 4, int(team_id))

    def find(self, pid: int) -> list[int]:
        return [i for i in range(len(self.records)) if self.player(i) == int(pid)]

    def to_payload(self) -> bytes:
        body = b"".join(bytes(r) for r in self.records)
        return wesys_payload(self.lead + body + self.trailer, self.prefix)


GAME_DIRS = (
    "~/Games/Pro Evolution Soccer 2015",
    "~/.wine/drive_c/Program Files (x86)/Pro Evolution Soccer 2015",
    "~/.wine/drive_c/Program Files/Pro Evolution Soccer 2015",
    "~/.local/share/wineprefixes/*/drive_c/Program Files*/Pro Evolution Soccer 2015",
    "~/.steam/steam/steamapps/common/Pro Evolution Soccer 2015",
    "~/.local/share/Steam/steamapps/common/Pro Evolution Soccer 2015",
)


def find_game_dir() -> str:
    env = os.environ.get("PES2015_DIR")
    candidates = ([env] if env else []) + [os.path.expanduser(p) for p in GAME_DIRS]
    for candidate in candidates:
        for path in glob.glob(candidate):
            if os.path.isfile(os.path.join(path, "Data", "dt10.cpk")):
                return path
    return ""


def database_cpks(game_dir: str) -> list[str]:
    out: list[str] = []
    base = os.path.join(game_dir, "Data", "dt10.cpk")
    if os.path.isfile(base):
        out.append(base)
    for name in mounted_packs(game_dir):
        out.append(os.path.join(game_dir, "download", name))
    return out


def open_players(paths: list[str]):
    out = []
    for path in paths:
        db = Cpk2015(path)
        for stem in PLAYER_STEMS:
            if db.entry(stem):
                out.append((path, stem, db.read_table(stem)))
    return out
