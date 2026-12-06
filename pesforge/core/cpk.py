"""CRI CPK reader/writer for PES / Football Life archives (header + TOC @UTF tables)."""

from __future__ import annotations

import os
import struct
from typing import Callable

from .wesys import wesys_unpack

MAGIC_ENC = b"\x1f\x9e\xf3\xf5"
LEAD = 0x800

TYPE_FMT = {
    0x0: ">B", 0x1: ">b", 0x2: ">H", 0x3: ">h",
    0x4: ">I", 0x5: ">i", 0x6: ">Q", 0x7: ">q",
    0x8: ">f", 0x9: ">d",
}
TYPE_SIZE = {
    0x0: 1, 0x1: 1, 0x2: 2, 0x3: 2,
    0x4: 4, 0x5: 4, 0x6: 8, 0x7: 8,
    0x8: 4, 0x9: 8,
}

ST_PERROW, ST_CONST, ST_ZERO = 0x50, 0x30, 0x10
T_STRING, T_DATA = 0x0A, 0x0B


def decrypt_utf(buf: bytes | bytearray, m: int = 0x0000655F, t: int = 0x00004115) -> bytes:
    """CRI's UTF-table obfuscation: XOR with a 32-bit LCG stream, restarting at the table."""
    out = bytearray(len(buf))
    for i, b in enumerate(buf):
        out[i] = b ^ (m & 0xFF)
        m = (m * t) & 0xFFFFFFFF
    return bytes(out)


def encrypt_utf(buf: bytes | bytearray, m: int = 0x0000655F, t: int = 0x00004115) -> bytes:
    """Obfuscate a @UTF table for storage — the XOR cipher is its own inverse."""
    return decrypt_utf(buf, m, t)


class Utf:
    """Parser and in-place integer patcher for CRI `@UTF` metadata tables."""

    def __init__(self, data: bytes | bytearray, base: int = 0):
        self.d = bytearray(data) if not isinstance(data, bytearray) else data
        self.base = base
        self.encrypted = False
        self.raw_base = base
        self.raw: bytes | None = None
        if self.d[base:base + 4] == MAGIC_ENC:
            size = struct.unpack_from(">I", decrypt_utf(self.d[base:base + 8]), 4)[0]
            self.raw = bytes(self.d[base:base + size])
            self.d = bytearray(decrypt_utf(self.raw))
            self.base = base = 0
            self.encrypted = True
        if self.d[base:base + 4] != b"@UTF":
            raise ValueError(f"no @UTF at {base:#x}: {bytes(self.d[base:base + 4])!r}")
        self.size = struct.unpack_from(">I", self.d, base + 4)[0]
        (
            self.rows_off,
            self.str_off,
            self.data_off,
            self.name_off,
            self.ncols,
            self.row_width,
            self.nrows,
        ) = struct.unpack_from(">IIIIHHI", self.d, base + 8)

        self.body = body = base + 8
        self.str_base = sbase = body + self.str_off
        self.strings: dict[int, str] = {}
        end = base + self.size
        cur = sbase
        while cur < end:
            try:
                nul = self.d.index(b"\x00", cur)
            except ValueError:
                break
            self.strings[cur - sbase] = self.d[cur:nul].decode("utf-8", "replace")
            cur = nul + 1

        self.cols: list[dict] = []
        p = body + 24
        for _ in range(self.ncols):
            flag = self.d[p]
            name_off = struct.unpack_from(">I", self.d, p + 1)[0]
            p += 5
            storage, ctype = flag & 0xF0, flag & 0x0F
            name = self.string(name_off)
            const = None
            if storage == ST_CONST:
                if ctype == T_STRING:
                    const = struct.unpack_from(">I", self.d, p)[0]
                    p += 4
                elif ctype == T_DATA:
                    const = struct.unpack_from(">II", self.d, p)
                    p += 8
                else:
                    const = struct.unpack_from(TYPE_FMT[ctype], self.d, p)[0]
                    p += TYPE_SIZE[ctype]
            self.cols.append({"name": name, "storage": storage, "type": ctype, "const": const})

    def string(self, off: int) -> str:
        return self.strings.get(off, "")

    def cipher(self) -> bytes:
        """Return the table bytes in their stored form (re-encrypted if needed)."""
        if self.encrypted:
            return encrypt_utf(self.d)
        return bytes(self.d[self.base:self.base + 8 + self.size])

    def row_cells(self, index: int) -> dict[str, tuple[int, int]]:
        """{column: (offset in self.d, type)} for per-row cells of `index`."""
        p = self.base + 8 + self.rows_off + index * self.row_width
        cells: dict[str, tuple[int, int]] = {}
        for col in self.cols:
            if col["storage"] != ST_PERROW:
                continue
            cells[col["name"]] = (p, col["type"])
            p += 4 if col["type"] == T_STRING else (8 if col["type"] == T_DATA else TYPE_SIZE[col["type"]])
        return cells

    def set_row_int(self, index: int, name: str, value: int) -> None:
        """Overwrite a u32 or u64 cell in place without altering table layout."""
        p, ctype = self.row_cells(index)[name]
        fmt = {0x4: ">I", 0x6: ">Q"}.get(ctype)
        if fmt is None:
            raise ValueError(f"{name} is not an unsigned int column")
        struct.pack_into(fmt, self.d, p, value)

    def rows(self):
        p = self.base + 8 + self.rows_off
        for _ in range(self.nrows):
            row = {}
            for col in self.cols:
                t, st = col["type"], col["storage"]
                if st == ST_CONST:
                    v = col["const"]
                    row[col["name"]] = self.string(v) if t == T_STRING else v
                    continue
                if st == ST_ZERO:
                    row[col["name"]] = None
                    continue
                if t == T_STRING:
                    off = struct.unpack_from(">I", self.d, p)[0]
                    p += 4
                    row[col["name"]] = self.string(off)
                elif t == T_DATA:
                    off, size = struct.unpack_from(">II", self.d, p)
                    p += 8
                    s = self.base + 8 + self.data_off + off
                    row[col["name"]] = bytes(self.d[s:s + size])
                else:
                    row[col["name"]] = struct.unpack_from(TYPE_FMT[t], self.d, p)[0]
                    p += TYPE_SIZE[t]
            yield row


class Cpk:
    """Streaming CRI CPK reader: reads header & TOC via seek instead of buffering the whole file."""

    def __init__(self, path: str):
        self.path = path
        self._full: bytearray | None = None
        with open(path, "rb") as f:
            head = f.read(0x4000)
        if head[:4] != b"CPK ":
            raise ValueError("not a CPK")
        self.header = Utf(head, 0x10)
        self.header_row = next(self.header.rows(), {})
        self.toc_off = self._find_toc_offset(head)
        if self.toc_off is None:
            raise ValueError("TOC not found")
        toc_size = self.header_row.get("TocSize") or 0
        if not toc_size:
            content_off = self.header_row.get("ContentOffset") or 0
            if content_off > self.toc_off:
                toc_size = content_off - self.toc_off
        if toc_size:
            with open(path, "rb") as f:
                f.seek(self.toc_off)
                toc_buf = f.read(toc_size)
            self.toc = Utf(toc_buf, 0)
        else:
            # Fallback: scan bounded window after TOC header
            with open(path, "rb") as f:
                f.seek(self.toc_off)
                probe = f.read(16)
                if probe[:4] == MAGIC_ENC:
                    sz = struct.unpack_from(">I", decrypt_utf(probe[:8]), 4)[0]
                elif probe[:4] == b"@UTF":
                    sz = struct.unpack_from(">I", probe, 4)[0] + 8
                else:
                    raise ValueError("TOC not found")
                f.seek(self.toc_off)
                toc_buf = f.read(sz)
            self.toc = Utf(toc_buf, 0)

    def _find_toc_offset(self, head: bytes) -> int | None:
        toc_off_hdr = self.header_row.get("TocOffset")
        if toc_off_hdr:
            cand = 0x10 + toc_off_hdr
            with open(self.path, "rb") as f:
                f.seek(cand)
                sig = f.read(0x14)
            if sig[:4] in (b"@UTF", MAGIC_ENC):
                return cand
            if sig[:4] == b"TOC " and sig[0x10:0x14] == b"@UTF":
                return cand + 0x10

        # Scan head window first, then full file if TOC is past 16 KiB
        for buf, base_off in ((head, 0),):
            found = self._scan_toc_markers(buf, base_off)
            if found is not None:
                return found
        # Rare: TOC past 16 KiB without TocOffset header field
        with open(self.path, "rb") as f:
            buf = f.read()
        self._full = bytearray(buf)
        return self._scan_toc_markers(buf, 0)

    def _scan_toc_markers(self, buf: bytes, base_off: int) -> int | None:
        pos = 0
        while True:
            i = buf.find(b"TOC ", pos)
            if i < 0:
                break
            if buf[i + 0x10:i + 0x14] == b"@UTF":
                return base_off + i + 0x10
            pos = i + 4
        pos = self.header.raw_base + 8 + self.header.size
        i = buf.find(MAGIC_ENC, pos)
        return (base_off + i) if i >= 0 else None

    @property
    def d(self) -> bytearray:
        """Lazy full-file buffer for legacy callers; prefer `read_span()`."""
        if self._full is None:
            with open(self.path, "rb") as f:
                self._full = bytearray(f.read())
        return self._full

    def read_span(self, offset: int, size: int) -> bytes:
        with open(self.path, "rb") as f:
            f.seek(offset)
            return f.read(size)

    def entries(self):
        yield from self.toc.rows()

    def listing(self):
        return [
            (
                r.get("DirName", ""),
                r.get("FileName", ""),
                r.get("FileSize") or 0,
                r.get("ExtractSize") or 0,
                r.get("FileOffset") or 0,
            )
            for r in self.entries()
        ]

    def read_file(self, row: dict) -> bytes:
        off = row["FileOffset"]
        size = row["FileSize"]
        xsize = row["ExtractSize"]
        raw = self.read_span(off, size)
        if size == xsize or raw[:8] != b"CRILAYLA":
            return raw
        return crilayla_decompress(raw)


class WesysCpk:
    """Streaming CPK reader/patcher shared by PES 2015 and PES 2019."""

    def __init__(
        self,
        path: str,
        player_table_cls: Callable | None = None,
        backup_fn: Callable | None = None,
    ):
        self.path = path
        self._player_table_cls = player_table_cls
        self._backup_fn = backup_fn
        try:
            with open(path, "rb") as f:
                head = f.read(0x2000)
        except OSError as exc:
            raise FileNotFoundError(getattr(exc, "errno", None) or 2, str(exc), path) from exc
        if head[:4] != b"CPK ":
            raise ValueError(f"{path}: not a CPK")
        self.header = Utf(head, 0x10)
        self.header_row = next(self.header.rows())
        self.toc_off = 0x10 + (self.header_row.get("TocOffset") or 0)
        size = (
            self.header_row.get("TocSize")
            or (self.header_row.get("ContentOffset") or 0) - self.toc_off
        )
        with open(path, "rb") as f:
            f.seek(self.toc_off)
            toc_buf = f.read(size)
        self.toc = Utf(toc_buf, 0)
        self.entries = [
            (
                r.get("FileName") or "",
                r.get("FileOffset") or 0,
                r.get("FileSize") or 0,
                r.get("ExtractSize") or 0,
            )
            for r in self.toc.rows()
        ]

    def __str__(self) -> str:
        return f"{os.path.basename(self.path)} ({len(self.entries):,} files)"

    def entry(self, stem: str):
        """(index, (name, offset, size, extract size)) for one .bin stem, or None."""
        for i, (fn, off, size, xsize) in enumerate(self.entries):
            base = fn[:-4] if fn.endswith(".bin") else fn
            if base == stem and size:
                return i, (fn, off, size, xsize)
        return None

    def stems(self) -> list[str]:
        return [fn[:-4] for fn, _o, size, _x in self.entries if size and fn.endswith(".bin")]

    def read_payload(self, off: int, size: int) -> bytes:
        with open(self.path, "rb") as f:
            f.seek(off + LEAD)
            payload = f.read(size)
        if payload[3:8] != b"WESYS":
            raise ValueError(f"{self.path}: no WESYS payload at {off + LEAD:#x}")
        csz = struct.unpack_from("<II", payload, 8)[0]
        if 16 + csz != size:
            raise ValueError(
                f"{self.path}: payload at {off + LEAD:#x} is {16 + csz} bytes, the TOC says {size}"
            )
        return payload

    def read_raw(self, stem: str) -> tuple[bytes, bytes]:
        found = self.entry(stem)
        if found is None:
            raise KeyError(f"{stem} not in {self.path}")
        _i, (_fn, off, size, _x) = found
        payload = self.read_payload(off, size)
        return wesys_unpack(payload), payload[:3]

    def read_table(self, stem: str):
        if self._player_table_cls is None:
            raise RuntimeError("No PlayerTable class bound to WesysCpk")
        return self._player_table_cls(*self.read_raw(stem))

    def next_payload(self, off: int) -> int:
        starts = [o + LEAD for _fn, o, size, _x in self.entries if size and o > off]
        return min(starts) if starts else os.path.getsize(self.path)

    def patch(self, stem: str, payload: bytes, backup_dir: str | None = None, append: bool = False):
        found = self.entry(stem)
        if found is None:
            raise KeyError(f"{stem} not in {self.path}")
        index, (_fn, off, size, _x) = found
        p_off = off + LEAD
        limit = self.next_payload(off)
        fits = not append and p_off + len(payload) <= limit
        span = max(size, len(payload)) if fits else size
        if backup_dir and self._backup_fn is not None:
            self._backup_fn(
                self.path,
                [(0x10, 8 + self.header.size), (self.toc_off, 8 + self.toc.size), (p_off, span)],
                backup_dir,
                stem,
            )
        if fits:
            where = p_off
        else:
            end = os.path.getsize(self.path)
            where = (end + LEAD - 1) & ~(LEAD - 1)
            self.toc.set_row_int(index, "FileOffset", where - LEAD)
        self._write(where, payload)
        self.toc.set_row_int(index, "FileSize", len(payload))
        self.toc.set_row_int(index, "ExtractSize", len(payload))
        if not fits:
            self._update_content_size()
        self._flush(self.toc, self.toc_off)
        return where, not fits

    def _write(self, off: int, data: bytes) -> None:
        with open(self.path, "r+b") as f:
            f.seek(off)
            f.write(data)

    def _flush(self, table: Utf, where: int) -> None:
        self._write(where, table.cipher())

    def _update_content_size(self) -> None:
        content_off = self.header_row.get("ContentOffset") or 0
        if not content_off:
            return
        aligned = (os.path.getsize(self.path) - content_off + LEAD - 1) & ~(LEAD - 1)
        if self.header_row.get("ContentSize") == aligned:
            return
        self.header.set_row_int(0, "ContentSize", aligned)
        self._flush(self.header, 0x10)


def crilayla_decompress(data: bytes | bytearray, out_size: int | None = None) -> bytes:
    """Decompress CRILAYLA-compressed CPK entries."""
    assert data[:8] == b"CRILAYLA"
    out_size = out_size or struct.unpack_from("<I", data, 8)[0]
    comp_size = struct.unpack_from("<I", data, 12)[0]
    body = data[16:16 + comp_size + 256]
    out = bytearray()
    src = body[::-1]
    pos = 0
    while len(out) < out_size:
        flags = src[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= out_size:
                break
            if flags & (1 << bit):
                b1, b2 = src[pos], src[pos + 1]
                pos += 2
                dist = (b1 | ((b2 & 0xF) << 8)) + 1
                length = (b2 >> 4) + 3
                start = len(out) - dist
                for k in range(length):
                    out.append(out[start + k])
            else:
                out.append(src[pos])
                pos += 1
    return bytes(out[:out_size])
