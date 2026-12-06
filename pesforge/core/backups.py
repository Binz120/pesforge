"""Unified backup, restore, prune, and human-readable change report helpers."""

from __future__ import annotations

import json
import os
import shutil
import time


def backup_regions(
    cpk_path: str,
    regions: list[tuple[int, int]],
    backup_dir: str | None,
    tag: str,
    vintage: str,
) -> str | None:
    """Save the byte ranges a patch will touch plus file size, under `<backup_dir>/<vintage>/`."""
    if not backup_dir:
        return None
    out = os.path.join(os.path.expanduser(backup_dir), vintage)
    os.makedirs(out, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    stem = os.path.splitext(os.path.basename(cpk_path))[0]
    name = f"{stem}.{tag}.{stamp}"
    n = 1
    while os.path.exists(os.path.join(out, name + ".json")):
        n += 1
        name = f"{stem}.{tag}.{stamp}-{n}"
    blob = bytearray()
    index = []
    with open(cpk_path, "rb") as f:
        for off, length in regions:
            f.seek(off)
            data = f.read(length)
            index.append({"off": off, "len": len(data), "at": len(blob)})
            blob += data
    with open(os.path.join(out, name + ".bin"), "wb") as f:
        f.write(blob)
    with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "kind": vintage,
                "mode": "regions",
                "cpk": os.path.abspath(cpk_path),
                "table": tag,
                "stamp": stamp,
                "file_size": os.path.getsize(cpk_path),
                "regions": index,
            },
            f,
            indent=2,
        )
    return os.path.join(out, name)


def backup_whole_file(
    src_path: str,
    backup_dir: str | None,
    vintage: str,
    tag: str = "Player",
    ext: str = ".bin",
    subdir: bool = True,
) -> str | None:
    """Back up an entire CPK or option file alongside its `.json` metadata sidecar."""
    if not backup_dir:
        return None
    out = os.path.join(os.path.expanduser(backup_dir), vintage) if subdir else os.path.expanduser(backup_dir)
    os.makedirs(out, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base_name = os.path.basename(src_path)
    if base_name.lower().endswith(".cpk"):
        base_name = base_name[:-4]
    prefix = f"{base_name}.{tag}.{stamp}" if subdir else f"{base_name}.{stamp}"
    n = 1
    while os.path.exists(os.path.join(out, prefix + ext)) or os.path.exists(
        os.path.join(out, prefix + ".json")
    ):
        n += 1
        prefix = f"{base_name}.{tag}.{stamp}-{n}" if subdir else f"{base_name}.{stamp}-{n}"
    shutil.copy2(src_path, os.path.join(out, prefix + ext))
    with open(os.path.join(out, prefix + ".json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "kind": vintage,
                "mode": "whole",
                "ext": ext,
                "cpk": os.path.abspath(src_path),
                "table": tag,
                "stamp": stamp,
                "file_size": os.path.getsize(src_path),
            },
            f,
            indent=2,
        )
    return os.path.join(out, prefix)


def backup_list(backup_dir: str, vintage: str | None = None, subdir: bool = True) -> list[str]:
    """Return backup base paths (newest first). If `vintage` is None, list across all vintages."""
    root = os.path.expanduser(backup_dir)
    if not os.path.isdir(root):
        return []
    bases: list[str] = []

    def _scan(folder: str, want_kind: str | None = None) -> None:
        if not os.path.isdir(folder):
            return
        for fname in os.listdir(folder):
            if not fname.endswith(".json"):
                continue
            base = os.path.join(folder, fname[:-5])
            try:
                with open(base + ".json", encoding="utf-8") as f:
                    meta = json.load(f)
                if want_kind and meta.get("kind") != want_kind:
                    continue
            except (OSError, ValueError):
                continue
            ext = meta.get("ext", ".bin")
            if os.path.isfile(base + ext) or os.path.isfile(base + ".cpk") or os.path.isfile(base + ".bin"):
                bases.append(base)

    if vintage is not None:
        if subdir:
            _scan(os.path.join(root, vintage))
        else:
            _scan(root, want_kind=vintage)
    else:
        _scan(root)
        for entry in os.listdir(root):
            sub = os.path.join(root, entry)
            if os.path.isdir(sub):
                _scan(sub)

    bases.sort(key=lambda p: os.path.getmtime(p + ".json"), reverse=True)
    return bases


def restore_backup(base: str) -> dict:
    """Restore either a region backup or a whole-file backup byte-for-byte."""
    base = base[:-5] if base.endswith(".json") else base
    with open(base + ".json", encoding="utf-8") as f:
        meta = json.load(f)
    target = meta["cpk"]
    if "regions" in meta:
        with open(base + ".bin", "rb") as f:
            blob = f.read()
        with open(target, "r+b") as f:
            for r in meta["regions"]:
                f.seek(r["off"])
                f.write(blob[r["at"]:r["at"] + r["len"]])
            if os.path.getsize(target) > meta["file_size"]:
                f.truncate(meta["file_size"])
    else:
        ext = meta.get("ext") or (".cpk" if os.path.isfile(base + ".cpk") else ".bin")
        shutil.copy2(base + ext, target)
    return meta


def prune_backups(directory: str, keep: int) -> int:
    """Delete all but the newest `keep` backups. `keep <= 0` keeps everything."""
    if not keep or keep <= 0 or not os.path.isdir(directory):
        return 0
    groups: dict[str, list[str]] = {}
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            groups.setdefault(name.rsplit(".", 1)[0], []).append(path)
    order = sorted(
        groups.values(),
        key=lambda files: max(os.path.getmtime(p) for p in files),
        reverse=True,
    )
    removed = 0
    for files in order[keep:]:
        for path in files:
            try:
                os.remove(path)
                removed += 1
            except OSError:
                pass
    return removed


def write_change_report(
    backup_dir: str,
    release_label: str,
    written: list[str],
    rows: list[tuple[int, str, object, object]],
) -> str:
    """Write a human-readable `changes-<stamp>.txt` diff beside backups."""
    os.makedirs(backup_dir, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = os.path.join(backup_dir, f"changes-{stamp}.txt")
    n = 1
    while os.path.exists(path):
        n += 1
        path = os.path.join(backup_dir, f"changes-{stamp}-{n}.txt")
    pids = {pid for pid, _f, _w, _n in rows}
    lines = [
        f"# PESForge save, {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"# release: {release_label}",
        f"# written: {', '.join(written)}",
        f"# players: {len(pids)}",
    ]
    for pid, key, was, now in rows:
        field = f"name ({key.split(':', 1)[1]})" if key.startswith("name:") else key
        lines.append(f"pid {pid}\t{field}\t{was} -> {now}")
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    except OSError:
        return ""
    return path
