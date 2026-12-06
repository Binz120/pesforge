"""Shared WESYS container compression/decompression utilities."""

from __future__ import annotations

import struct
import zlib

DEFAULT_PREFIX = b"\x00\x10\x81"


def is_wesys(buf: bytes | bytearray) -> bool:
    return len(buf) >= 16 and buf[3:8] == b"WESYS"


def wesys_pack(raw: bytes | bytearray, prefix: bytes = DEFAULT_PREFIX, level: int = 9) -> bytes:
    """Wrap `raw` bytes into a `[3-byte prefix][WESYS][u32 csz][u32 usz][zlib]` payload."""
    data = bytes(raw)
    comp = zlib.compress(data, level)
    return prefix + b"WESYS" + struct.pack("<II", len(comp), len(data)) + comp


def wesys_unpack(payload: bytes | bytearray) -> bytes:
    """Decompress and verify a standalone WESYS payload."""
    if not is_wesys(payload):
        raise ValueError("not a WESYS payload")
    csz, usz = struct.unpack_from("<II", payload, 8)
    dec = zlib.decompressobj()
    out = dec.decompress(payload[16:16 + csz])
    if not dec.eof or len(out) != usz:
        raise ValueError(f"truncated WESYS payload: got {len(out)} of {usz} bytes")
    return out
