"""Shared classic-era option file (PES 5 / PES 6) crypto, player/team/squad codecs."""

from __future__ import annotations

import os
import struct

from pesforge.core.bitfields import bit_get, bit_set

REC = 124
PLAYERS = 5000
CREATED = 184
NAME_LEN = 16
NATIONAL_MAX = 63
SIG_OFF = 5132
TEAM_REC = 72
EDIT_SAVE = False

KEYPC = bytes((
    115, 96, 225, 198, 31, 60, 173, 66, 11, 88, 185, 254, 55, 180, 5, 250,
    163, 80, 145, 54, 79, 44, 93, 178, 59, 72, 105, 110, 103, 164, 181, 106,
    211, 64, 65, 166, 127, 28, 13, 34, 107, 56, 25, 222, 151, 148, 101, 218,
    3, 48, 241, 22, 175, 12, 189, 146, 155, 40, 201, 78, 199, 132, 21, 74,
    51, 32, 161, 134, 223, 252, 109, 2, 203, 24, 121, 190, 247, 116, 197, 186,
    99, 16, 81, 246, 15, 236, 29, 114, 251, 8, 41, 46, 39, 100, 117, 42,
    147, 0, 1, 102, 63, 220, 205, 226, 43, 248, 217, 158, 87, 84, 37, 154,
    195, 240, 177, 214, 111, 204, 125, 82, 91, 232, 137, 14, 135, 68, 213, 10,
    243, 224, 97, 70, 159, 188, 45, 194, 139, 216, 57, 126, 183, 52, 133, 122,
    35, 208, 17, 182, 207, 172, 221, 50, 187, 200, 233, 238, 231, 36, 53, 234,
    83, 192, 193, 38, 255, 156, 141, 162, 235, 184, 153, 94, 23, 20, 229, 90,
    131, 176, 113, 150, 47, 140, 61, 18, 27, 168, 73, 206, 71, 4, 149, 202,
    179, 160, 33, 6, 95, 124, 237, 130, 75, 152, 249, 62, 119, 244, 69, 58,
    227, 144, 209, 118, 143, 108, 157, 242, 123, 136, 169, 174, 167, 228, 245, 170,
    19, 128, 129, 230, 191, 92, 77, 98, 171, 120, 89, 30, 215, 212, 165, 26,
    67, 112, 49, 86, 239, 76, 253, 210, 219, 104, 9, 142, 7, 196, 85, 138,
))


class NotAnOptionFile(ValueError):
    """Wrong size or missing classic option-file signature."""


def convert(buf: bytearray) -> None:
    for i in range(len(buf)):
        buf[i] ^= KEYPC[i & 255]


def cipher_blocks(buf: bytearray, enc: bool, block: list[int], blobsize: list[int], key: list[int], xor_c: int, sub_c: int) -> None:
    klen = len(key)
    for b in range(1, 10):
        j = 0
        for k in range(block[b], block[b] + blobsize[b], 4):
            w = struct.unpack_from("<I", buf, k)[0]
            if enc:
                w = (key[j] + ((w ^ xor_c) - sub_c)) & 0xFFFFFFFF
            else:
                w = (((w - key[j]) + sub_c) & 0xFFFFFFFF) ^ xor_c
            struct.pack_into("<I", buf, k, w)
            j = (j + 1) % klen


def block_sums(buf: bytes | bytearray, block: list[int], blobsize: list[int]) -> list[int]:
    out: list[int] = []
    for b in range(10):
        s = 0
        for k in range(block[b], block[b] + blobsize[b], 4):
            s = (s + struct.unpack_from("<I", buf, k)[0]) & 0xFFFFFFFF
        out.append(s)
    return out


def encode_name(text: str) -> bytes:
    b = text.encode("utf-16-le")[:30]
    return b + b"\x00" * (32 - len(b))


def encode_shirt(text: str) -> bytes:
    out = bytearray(16)
    for i, ch in enumerate(text.upper()[:15]):
        out[i] = ord(ch) if 65 <= ord(ch) <= 90 or ch in "._ " else 32
    return bytes(out)


class ClassicPlayerTable:
    """5,000 market players + 184 created slots (124 bytes each)."""

    FIELD_BY_LABEL: dict[str, tuple[int, int, int]] = {}
    ABILITIES: tuple[str, ...] = ()

    def __init__(self, raw: bytes, prefix=None):
        if len(raw) != (PLAYERS + CREATED) * REC:
            raise ValueError(f"player table is not {PLAYERS + CREATED} x {REC}: {len(raw)} bytes")
        self.records = [bytearray(raw[i:i + REC]) for i in range(0, len(raw), REC)]

    def __len__(self) -> int:
        return len(self.records)

    def pid(self, i: int) -> int:
        return i if i < PLAYERS else 32768 + i - PLAYERS

    def _utf16(self, i: int, off: int) -> str:
        rec = self.records[i]
        end = 30
        for n in range(0, 30, 2):
            if rec[off + n] == 0 and rec[off + n + 1] == 0:
                end = n
                break
        return bytes(rec[off:off + end]).decode("utf-16-le", "replace")

    def name(self, i: int) -> str:
        return self._utf16(i, 0)

    def shirt(self, i: int) -> str:
        return bytes(self.records[i][32:48]).split(b"\x00")[0].decode("latin-1")

    def japanese(self, i: int) -> str:
        return ""

    def get(self, i: int, label: str) -> int:
        bit, width, add = self.FIELD_BY_LABEL[label]
        return bit_get(self.records[i], bit, width, add)

    def set(self, i: int, label: str, value: int) -> None:
        bit, width, add = self.FIELD_BY_LABEL[label]
        hi = add + (1 << width) - 1
        if label in self.ABILITIES:
            hi = min(hi, 99)
        bit_set(self.records[i], bit, width, add, max(add, min(hi, int(value))))

    def set_name(self, i: int, full: str | None = None, shirt: str | None = None, japanese=None) -> None:
        rec = self.records[i]
        if full is not None:
            rec[0:32] = encode_name(full)
            rec[48:50] = b"\xcd\xcd"
            bit_set(rec, 400, 1, 0, 1)
            bit_set(rec, 402, 1, 0, 1)
        if shirt is not None:
            rec[32:48] = encode_shirt(shirt)
            bit_set(rec, 401, 1, 0, 1)

    def find(self, needle: str) -> list[int]:
        needle = needle.strip()
        if needle.isdigit():
            pid = int(needle)
            if pid < PLAYERS:
                return [pid]
            if 32768 <= pid < 32768 + CREATED:
                return [PLAYERS + pid - 32768]
            return []
        low = needle.lower()
        return [
            i for i in range(len(self.records))
            if low in self.name(i).lower() or low in self.shirt(i).lower()
        ]

    def find_by_pid(self, pid: int) -> list[int]:
        if 0 <= pid < PLAYERS:
            return [pid]
        if 32768 <= pid < 32768 + CREATED:
            return [PLAYERS + pid - 32768]
        return []

    def to_payload(self) -> bytes:
        return b"".join(bytes(r) for r in self.records)


class ClassicTeamTable:
    def __init__(self, raw: bytes, prefix=None):
        if len(raw) % TEAM_REC:
            raise ValueError(f"team table is not a multiple of {TEAM_REC}: {len(raw)} bytes")
        self.records = [bytearray(raw[i:i + TEAM_REC]) for i in range(0, len(raw), TEAM_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def id(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], 0)[0]

    def name(self, i: int) -> str:
        return self.records[i][2:].split(b"\x00")[0].decode("utf-8", "replace")


class ClassicAssignmentTable:
    ASSIGN_REC = 6

    def __init__(self, raw: bytes, prefix=None):
        if len(raw) % self.ASSIGN_REC:
            raise ValueError(f"assignment table is not a multiple of {self.ASSIGN_REC}: {len(raw)} bytes")
        self.records = [bytearray(raw[i:i + self.ASSIGN_REC]) for i in range(0, len(raw), self.ASSIGN_REC)]

    def __len__(self) -> int:
        return len(self.records)

    def player(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], 0)[0]

    def team(self, i: int) -> int:
        return struct.unpack_from("<H", self.records[i], 2)[0]

    def number(self, i: int) -> int:
        return self.records[i][4]


def classic_club_name(data: bytes | bytearray, club_block: int, club_rec: int, c: int) -> str:
    raw = bytes(data[club_block + c * club_rec: club_block + c * club_rec + 49]).split(b"\x00")[0]
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def classic_squad(data: bytes | bytearray, squad_block: int, slots_off: int, nums_off: int, c: int):
    slots = squad_block + slots_off + c * 64
    nums = squad_block + nums_off + c * 32
    ids, numbers = [], []
    for s in range(32):
        pid = data[slots + s * 2] | (data[slots + s * 2 + 1] << 8)
        n = data[nums + s]
        ids.append(pid)
        numbers.append(None if n == 255 else n + 1)
    return ids, numbers
