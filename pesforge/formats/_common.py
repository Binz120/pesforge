"""Shared format-layer helpers: DpFileList parser and O(1) PID-indexed player mixins."""

from __future__ import annotations

import os


def mounted_packs(game_dir: str) -> list[str]:
    """Return CPK filenames listed in `download/DpFileList.bin` that exist on disk."""
    path = os.path.join(os.path.expanduser(game_dir or ""), "download", "DpFileList.bin")
    try:
        with open(path, "rb") as f:
            blob = f.read()
    except OSError:
        return []
    names: list[str] = []
    run = b""
    for b in blob + b"\x00":
        if 32 <= b < 127:
            run += bytes([b])
        else:
            if run.lower().endswith(b".cpk"):
                names.append(run.decode())
            run = b""
    out: list[str] = []
    for name in names:
        if name not in out and os.path.isfile(os.path.join(os.path.expanduser(game_dir), "download", name)):
            out.append(name)
    return out


class PidIndexMixin:
    """Provides O(1) player-ID lookup (`find_by_pid`) alongside `find()`."""

    def build_pid_index(self) -> dict[int, list[int]]:
        idx: dict[int, list[int]] = {}
        for i in range(len(self.records)):  # type: ignore[attr-defined]
            idx.setdefault(self.pid(i), []).append(i)  # type: ignore[attr-defined]
        self._pid_index = idx
        return idx

    def find_by_pid(self, pid: int) -> list[int]:
        idx = getattr(self, "_pid_index", None)
        if idx is None:
            idx = self.build_pid_index()
        return list(idx.get(int(pid), ()))
