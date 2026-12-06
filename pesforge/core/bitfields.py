"""Shared little-endian bitfield & name-slot codecs."""

from __future__ import annotations


def bit_get(rec: bytes | bytearray | memoryview, bit: int, width: int, add: int = 0) -> int:
    """Read an unsigned bitfield starting at `bit` of `width` bits, plus `add`."""
    byte_off = bit >> 3
    bit_off = bit & 7
    nbytes = (bit_off + width + 7) >> 3
    val = int.from_bytes(rec[byte_off:byte_off + nbytes], "little")
    return ((val >> bit_off) & ((1 << width) - 1)) + add


def bit_set(rec: bytearray, bit: int, width: int, add: int, value: int) -> None:
    """Write `value - add` into `width` bits starting at `bit` in `rec`."""
    byte_off = bit >> 3
    bit_off = bit & 7
    nbytes = (bit_off + width + 7) >> 3
    raw_mask = (1 << width) - 1
    shifted_mask = raw_mask << bit_off
    chunk = int.from_bytes(rec[byte_off:byte_off + nbytes], "little")
    chunk = (chunk & ~shifted_mask) | (((int(value) - add) & raw_mask) << bit_off)
    rec[byte_off:byte_off + nbytes] = chunk.to_bytes(nbytes, "little")


def encode_utf8_slot(text: str, slot_len: int) -> bytes:
    """UTF-8 bytes for one fixed-width slot: never splits a codepoint, zero-padded."""
    b = str(text).encode("utf-8")[: max(0, slot_len - 1)]
    while b:
        try:
            b.decode("utf-8")
            break
        except UnicodeDecodeError:
            b = b[:-1]
    return b + b"\x00" * (slot_len - len(b))


def decode_utf8_slot(buf: bytes | bytearray) -> str:
    """Decode a NUL-terminated UTF-8 name slot."""
    return bytes(buf).split(b"\x00", 1)[0].decode("utf-8", "replace")
