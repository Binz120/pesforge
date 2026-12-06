"""Stateful PESForge editor session driving desktop UIs and RPC clients."""

from __future__ import annotations

import json
import os
import subprocess
import time

from pesforge.core import backups as _backups
from pesforge.core import config as settings
from pesforge.core import detect, reference, theme
from pesforge.formats import EDITABLE, VINTAGE_NAMES, VINTAGES, pes2021


class Session:
    """In-memory editor state over one loaded PES database."""

    def __init__(self):
        self.vintage: str = ""
        self.mod = None
        self.table = None
        self.teams = None
        self.assign = None
        self.source: str = ""
        self.source_name: str = ""
        self.game: str = ""
        self.packs: list[str] = []
        self.clubs: dict[int, str] = {}
        self.assign_by_pid: dict[int, list[int]] = {}
        self.rows: list[dict] = []
        self.checked: set[int] = set()
        self.dirty: set[tuple[int, str]] = set()
        self.originals: dict[tuple[int, str], object] = {}
        self.undo_stack: list[dict] = []
        self.redo_stack: list[dict] = []
        self._last_coalesce: tuple[int, str, float] | None = None
        self._country_choices_cache: dict[str, list[dict]] = {}

    # ------------------------------------------------------------------ state & theme
    def get_config_and_theme(self, desktop_mode: str = "dark") -> dict:
        cfg = settings.load()
        mode = str(cfg.get("mode", "")).strip().lower()
        effective_mode = mode if mode in ("light", "dark") else (
            desktop_mode if desktop_mode in ("light", "dark") else "dark"
        )
        palette = theme.choice(cfg)
        return {
            "config": cfg,
            "effective_mode": effective_mode,
            "palette": palette,
            "palettes": [{"id": k, "label": lbl} for k, lbl in theme.CHOICES],
            "tokens": theme.tokens(palette, effective_mode),
        }

    def set_config(self, changes: dict, desktop_mode: str = "dark") -> dict:
        cfg = settings.load()
        for k, v in (changes or {}).items():
            if k in settings.DEFAULTS:
                cfg[k] = v
        settings.save(cfg)
        return self.get_config_and_theme(desktop_mode)

    def get_state(self) -> dict:
        edit_saves = (
            settings.edit_save_files()
            if self.mod is not None and getattr(self.mod, "EDIT_SAVE", True)
            else []
        )
        return {
            "loaded": self.table is not None,
            "vintage": self.vintage,
            "vintage_label": VINTAGE_NAMES.get(self.vintage, ""),
            "short_label": VINTAGES[self.vintage]["short_label"] if self.vintage in VINTAGES else "",
            "source": self.source,
            "source_name": self.source_name,
            "game_dir": self.game,
            "total_players": len(self.rows),
            "dirty_count": len(self.dirty),
            "dirty_players": len({i for i, _k in self.dirty}),
            "checked_count": len(self.checked),
            "can_undo": bool(self.undo_stack),
            "can_redo": bool(self.redo_stack),
            "undo_desc": self.undo_stack[-1]["desc"] if self.undo_stack else "",
            "redo_desc": self.redo_stack[-1]["desc"] if self.redo_stack else "",
            "edit_saves": edit_saves,
            "not_read_note": detect.NOT_READ,
        }

    def discover_installs(self) -> dict:
        cfg = settings.load()
        recents = [
            r for r in cfg.get("recent_databases", [])
            if isinstance(r, dict) and r.get("path") and os.path.isfile(r["path"])
        ]
        return {
            "installs": detect.discover_installs(),
            "recent": recents,
            "edit_saves": settings.edit_save_files(),
            "start_folder": detect.import_start_folder(),
        }

    def probe_pick(self, path: str) -> dict:
        is_dir = os.path.isdir(path)
        details, can_load, target = detect.describe_pick(path)
        vintage = ""
        if can_load and target:
            vintage, _note = detect.probe_database(target)
        return {
            "path": path,
            "is_dir": is_dir,
            "details": details,
            "can_load": bool(can_load),
            "target": target or "",
            "target_name": os.path.basename(target) if target else "",
            "vintage": vintage,
            "vintage_label": VINTAGE_NAMES.get(vintage, ""),
        }

    # ------------------------------------------------------------------ load / unload
    def load_database(self, path: str) -> dict:
        path = os.path.abspath(os.path.expanduser(path))
        vintage, note = ("", "") if os.path.isdir(path) else detect.probe_database(path)
        if vintage not in VINTAGES:
            for where in (
                (path,) if os.path.isdir(path)
                else (os.path.dirname(path), detect.install_of(path))
            ):
                target, v2, n2 = detect.find_database(where)
                if target and v2 in VINTAGES:
                    path, vintage, note = target, v2, n2
                    break
        if vintage not in VINTAGES:
            raise ValueError(f"{os.path.basename(path)}: {vintage} — {note}")

        mod = VINTAGES[vintage]["module"]
        db = mod.Cpk(path)
        table = db.read_table("Player")
        teams = mod.TeamTable(*db.read_raw("Team"))
        assign = mod.AssignmentTable(*db.read_raw("PlayerAssignment"))

        self.vintage = vintage
        self.mod = mod
        self.table = table
        self.teams = teams
        self.assign = assign
        self.source = path
        self.source_name = os.path.basename(path)
        self.game = detect.install_of(path)
        self.packs = mod.database_cpks(self.game) if self.game else [path]
        self.clubs = {teams.id(i): teams.name(i) for i in range(len(teams))}
        self.assign_by_pid = {}
        for i in range(len(assign)):
            self.assign_by_pid.setdefault(assign.player(i), []).append(i)

        if hasattr(table, "build_pid_index"):
            table.build_pid_index()

        self.dirty.clear()
        self.originals.clear()
        self.checked.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._last_coalesce = None
        self.rows = self._build_rows()

        settings.record_recent_database(path, vintage, VINTAGE_NAMES.get(vintage, vintage))

        first_idx = self._first_named_index()
        return {
            "state": self.get_state(),
            "first_index": first_idx,
            "bulk_fields": self.bulk_fields_info(),
            "note": note,
        }

    def unload_database(self, force: bool = False) -> dict:
        if self.table is not None and self.dirty and not force:
            raise ValueError(f"{len(self.dirty)} unsaved edit(s) pending")
        self.vintage = ""
        self.mod = None
        self.table = self.teams = self.assign = None
        self.source = self.source_name = self.game = ""
        self.packs = []
        self.clubs = {}
        self.assign_by_pid = {}
        self.rows = []
        self.checked.clear()
        self.dirty.clear()
        self.originals.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._last_coalesce = None
        return {"state": self.get_state()}

    def _club_rows(self, pid: int) -> list[int]:
        limit = getattr(self.mod, "NATIONAL_MAX", pes2021.NATIONAL_MAX)
        return [r for r in self.assign_by_pid.get(pid, ()) if self.assign.team(r) > limit]

    def _position_name(self, value: int) -> str:
        names = self.mod.POSITION_NAMES
        return names[value] if 0 <= value < len(names) else str(value)

    def _build_rows(self) -> list[dict]:
        t = self.table
        mod = self.mod
        clubs = self.clubs
        assign = self.assign
        rows: list[dict] = []
        for i in range(len(t)):
            pid = t.pid(i)
            name = t.name(i)
            c_rows = self._club_rows(pid)
            club = clubs.get(assign.team(c_rows[0]), "") if c_rows else ""
            squad_num = assign.number(c_rows[0]) if c_rows else 0
            pos_val = t.get(i, "Position")
            pos_name = self._position_name(pos_val)
            ovr = reference.overall_rating(t, i, mod)
            rows.append(
                {
                    "index": i,
                    "pid": pid,
                    "pid_str": str(pid),
                    "name": name,
                    "name_l": name.lower(),
                    "club": club,
                    "club_l": club.lower(),
                    "squad_number": squad_num,
                    "pos": pos_name,
                    "pos_group": reference.position_group(pos_name),
                    "ovr": ovr,
                    "ovr_tier": reference.tier_of(ovr),
                    "edited": False,
                    "search_key": f"{name}\x00{club}\x00{t.shirt(i)}".lower(),
                }
            )
        return rows

    def _refresh_row_cache(self, index: int) -> None:
        row = self.rows[index]
        t = self.table
        name = t.name(index)
        pos_name = self._position_name(t.get(index, "Position"))
        ovr = reference.overall_rating(t, index, self.mod)
        row["name"] = name
        row["name_l"] = name.lower()
        row["pos"] = pos_name
        row["pos_group"] = reference.position_group(pos_name)
        row["ovr"] = ovr
        row["ovr_tier"] = reference.tier_of(ovr)
        row["edited"] = any(idx == index for idx, _k in self.dirty)
        row["search_key"] = f"{name}\x00{row['club']}\x00{t.shirt(index)}".lower()

    def _first_named_index(self) -> int | None:
        if not self.rows:
            return None
        for r in self.rows[:128]:
            if r["name"]:
                return r["index"]
        return 0

    # ------------------------------------------------------------------ query & selection
    def query_players(
        self,
        search: str = "",
        pos_group: str = "ALL",
        edited_only: bool = False,
        hide_blank: bool = True,
        sort_by: str = "id",
        sort_desc: bool = False,
        offset: int = 0,
        limit: int = 200,
    ) -> dict:
        if self.table is None:
            return {"total": 0, "filtered": 0, "offset": 0, "items": [], "checked_count": 0}
        q = (search or "").strip().lower()
        pg = (pos_group or "ALL").upper()
        is_digits = q.isdigit()
        rows = self.rows

        matched: list[dict] = []
        for r in rows:
            if hide_blank and not r["name"] and not r["edited"]:
                continue
            if edited_only and not r["edited"]:
                continue
            if pg != "ALL" and r["pos_group"] != pg:
                continue
            if q:
                if is_digits:
                    if not r["pid_str"].startswith(q) and q not in r["search_key"]:
                        continue
                elif q not in r["search_key"]:
                    continue
            matched.append(r)

        key_map = {
            "id": lambda r: r["pid"],
            "name": lambda r: r["name_l"],
            "club": lambda r: r["club_l"],
            "ovr": lambda r: r["ovr"],
            "pos": lambda r: r["pos"],
            "edited": lambda r: (1 if r["edited"] else 0, r["pid"]),
        }
        key_fn = key_map.get(sort_by, key_map["id"])
        if sort_by != "id" or sort_desc:
            matched.sort(key=key_fn, reverse=bool(sort_desc))

        total_filtered = len(matched)
        start = max(0, int(offset))
        end = start + max(1, min(50000, int(limit)))
        checked = self.checked
        items = [
            {
                "index": r["index"],
                "pid": r["pid"],
                "name": r["name"],
                "club": r["club"],
                "squad_number": r["squad_number"],
                "pos": r["pos"],
                "pos_group": r["pos_group"],
                "ovr": r["ovr"],
                "ovr_tier": r["ovr_tier"],
                "edited": r["edited"],
                "checked": r["index"] in checked,
            }
            for r in matched[start:end]
        ]
        return {
            "total": len(rows),
            "filtered": total_filtered,
            "offset": start,
            "items": items,
            "checked_count": len(checked),
        }

    def set_checked(self, indexes: list[int], checked: bool) -> dict:
        n = len(self.rows)
        for idx in indexes:
            if 0 <= idx < n:
                if checked:
                    self.checked.add(idx)
                else:
                    self.checked.discard(idx)
        return {"checked_count": len(self.checked), "state": self.get_state()}

    def clear_checked(self) -> dict:
        self.checked.clear()
        return {"checked_count": 0, "state": self.get_state()}

    def check_filtered(
        self,
        search: str = "",
        pos_group: str = "ALL",
        edited_only: bool = False,
        hide_blank: bool = True,
        checked: bool = True,
    ) -> dict:
        if self.table is None:
            return {"checked_count": 0, "state": self.get_state()}
        q = (search or "").strip().lower()
        pg = (pos_group or "ALL").upper()
        is_digits = q.isdigit()
        for r in self.rows:
            if hide_blank and not r["name"] and not r["edited"]:
                continue
            if edited_only and not r["edited"]:
                continue
            if pg != "ALL" and r["pos_group"] != pg:
                continue
            if q:
                if is_digits:
                    if not r["pid_str"].startswith(q) and q not in r["search_key"]:
                        continue
                elif q not in r["search_key"]:
                    continue
            if checked:
                self.checked.add(r["index"])
            else:
                self.checked.discard(r["index"])
        return {"checked_count": len(self.checked), "state": self.get_state()}

    # ------------------------------------------------------------------ player detail
    def _name_limit(self) -> int:
        return int(getattr(self.mod, "NAME_SLOT", getattr(self.mod, "NAME_LEN", 45))) - 1

    def _player_values_map(self, index: int, use_originals: bool = False) -> dict[str, int]:
        t = self.table
        out: dict[str, int] = {}
        for label in self.mod.ABILITIES:
            val = self.originals.get((index, label)) if use_originals else None
            out[label] = int(val) if val is not None else t.get(index, label)
        return out

    def _nationality_choices(self) -> list[dict]:
        key = self.vintage
        if key not in self._country_choices_cache:
            names = getattr(self.mod, "NATION_NAMES", None)
            span = len(names) if names else 512
            self._country_choices_cache[key] = [
                {"value": c, "label": reference.country_name(self.mod, c)}
                for c in range(span)
            ]
        return self._country_choices_cache[key]

    def get_player(self, index: int) -> dict:
        if self.table is None:
            raise ValueError("no database loaded")
        if not 0 <= index < len(self.rows):
            raise IndexError(f"player index out of range: {index}")

        t = self.table
        mod = self.mod
        pid = t.pid(index)
        c_rows = self._club_rows(pid)
        club = self.clubs.get(self.assign.team(c_rows[0]), "") if c_rows else ""
        squad_number = self.assign.number(c_rows[0]) if c_rows else 0
        pos_val = t.get(index, "Position")
        pos_name = self._position_name(pos_val)
        pos_grp = reference.position_group(pos_name)

        vals_now = self._player_values_map(index, use_originals=False)
        vals_orig = self._player_values_map(index, use_originals=True)
        ovr = reference.overall_rating(t, index, mod)
        orig_pos = self.originals.get((index, "Position"))
        orig_ovr = reference.overall_rating_from_values(
            vals_orig, orig_pos if orig_pos is not None else pos_val, mod
        )

        # Grouped abilities
        order = reference.grouped_ability_order(mod)
        groups_dict: dict[str, list[dict]] = {}
        for label in order:
            grp = reference.ability_group(label)
            val = vals_now[label]
            lo, hi = reference.field_range(mod, label)
            orig = self.originals.get((index, label))
            edited = orig is not None and orig != val
            groups_dict.setdefault(grp, []).append(
                {
                    "label": label,
                    "value": val,
                    "original": orig if edited else None,
                    "min": lo,
                    "max": hi,
                    "tier": reference.tier_of(val),
                    "edited": edited,
                }
            )
        ability_groups = []
        for grp_name, _ in reference.ABILITY_GROUPS:
            items = groups_dict.get(grp_name, [])
            if not items:
                continue
            avg = round(sum(x["value"] for x in items) / len(items))
            ability_groups.append(
                {
                    "name": grp_name,
                    "avg": avg,
                    "avg_tier": reference.tier_of(avg),
                    "fields": items,
                }
            )
        if "Other" in groups_dict:
            items = groups_dict["Other"]
            avg = round(sum(x["value"] for x in items) / len(items))
            ability_groups.append({"name": "Other", "avg": avg, "avg_tier": reference.tier_of(avg), "fields": items})

        # Playable positions (PES 2019 & PES 2021)
        playable: dict[str, int] = {}
        for pname in mod.POSITION_NAMES:
            if pname == "?":
                continue
            for prefix in ("Pos ", "Play "):
                if (prefix + pname) in mod.FIELD_BY_LABEL:
                    playable[pname] = t.get(index, prefix + pname)
                    break

        # Name slots
        slots_meta = getattr(
            mod, "NAME_SLOTS",
            (("Name", "full"), ("Shirt Name", "shirt"), ("Japanese Name", "japanese")),
        )
        name_slots = []
        getters = {"full": t.name, "shirt": t.shirt, "japanese": t.japanese}
        for display, slot_key in slots_meta:
            val = getters[slot_key](index)
            key = f"name:{slot_key}"
            orig = self.originals.get((index, key))
            edited = orig is not None and orig != val
            name_slots.append(
                {
                    "label": display,
                    "key": key,
                    "slot": slot_key,
                    "value": val,
                    "original": orig if edited else None,
                    "edited": edited,
                }
            )

        # Bio fields
        bio_labels = getattr(mod, "BIO_LABELS", None) or (
            "Height", "Weight", "Age", "Nationality", "Form",
            "Weak Foot Usage", "Weak Foot Accuracy", "Injury Resistance", "Reputation",
        )
        default_bio_ranges = {
            "Height": (150, 215), "Weight": (55, 110), "Age": (15, 50),
            "Nationality": (0, 511), "Form": (1, 8), "Weak Foot Usage": (1, 4),
            "Weak Foot Accuracy": (1, 4), "Injury Resistance": (1, 4), "Reputation": (1, 8),
        }
        bio_ranges = getattr(mod, "BIO_RANGES", None) or default_bio_ranges
        choice_fields = getattr(mod, "CHOICE_FIELDS", {})
        bio_items = []
        for label in bio_labels:
            if label not in mod.FIELD_BY_LABEL or label not in bio_ranges:
                continue
            lo, hi = bio_ranges[label]
            val = t.get(index, label)
            orig = self.originals.get((index, label))
            edited = orig is not None and orig != val
            if label == "Nationality":
                bio_items.append(
                    {
                        "key": label,
                        "label": label,
                        "kind": "country",
                        "value": val,
                        "original": orig if edited else None,
                        "min": lo,
                        "max": hi,
                        "choices": self._nationality_choices(),
                        "edited": edited,
                    }
                )
            elif label in choice_fields:
                bio_items.append(
                    {
                        "key": label,
                        "label": label,
                        "kind": "choice",
                        "value": val,
                        "original": orig if edited else None,
                        "min": lo,
                        "max": hi,
                        "choices": [{"value": idx, "label": ch} for idx, ch in enumerate(choice_fields[label])],
                        "edited": edited,
                    }
                )
            else:
                bio_items.append(
                    {
                        "key": label,
                        "label": label,
                        "kind": "number",
                        "value": val,
                        "original": orig if edited else None,
                        "min": lo,
                        "max": hi,
                        "choices": None,
                        "edited": edited,
                    }
                )

        # Playing Style & Foot
        snames = reference.style_names(mod)
        style_val = t.get(index, "Playing Style")
        style_orig = self.originals.get((index, "Playing Style"))
        style_edited = style_orig is not None and style_orig != style_val
        if snames:
            bio_items.append(
                {
                    "key": "Playing Style",
                    "label": "Playing Style",
                    "kind": "choice",
                    "value": min(style_val, len(snames) - 1),
                    "original": style_orig if style_edited else None,
                    "min": 0,
                    "max": len(snames) - 1,
                    "choices": [{"value": idx, "label": s} for idx, s in enumerate(snames)],
                    "edited": style_edited,
                }
            )
        else:
            lo, hi = reference.field_range(mod, "Playing Style")
            bio_items.append(
                {
                    "key": "Playing Style",
                    "label": "Playing Style",
                    "kind": "number",
                    "value": style_val,
                    "original": style_orig if style_edited else None,
                    "min": lo,
                    "max": hi,
                    "choices": None,
                    "edited": style_edited,
                }
            )

        foot_val = t.get(index, "Foot")
        foot_orig = self.originals.get((index, "Foot"))
        foot_edited = foot_orig is not None and foot_orig != foot_val
        bio_items.append(
            {
                "key": "Foot",
                "label": "Stronger Foot",
                "kind": "choice",
                "value": foot_val,
                "original": foot_orig if foot_edited else None,
                "min": 0,
                "max": 1,
                "choices": [{"value": 0, "label": "Right"}, {"value": 1, "label": "Left"}],
                "edited": foot_edited,
            }
        )

        # Skills & COM Playing Styles
        skills_list = []
        for s in mod.SKILLS:
            key = f"Skill: {s}"
            active = bool(t.get(index, key))
            orig = self.originals.get((index, key))
            skills_list.append(
                {
                    "key": key,
                    "label": s,
                    "active": active,
                    "edited": orig is not None and bool(orig) != active,
                }
            )
        com_list = []
        for s in getattr(mod, "COM_STYLES", ()):
            key = f"Style: {s}"
            active = bool(t.get(index, key))
            orig = self.originals.get((index, key))
            com_list.append(
                {
                    "key": key,
                    "label": s,
                    "active": active,
                    "edited": orig is not None and bool(orig) != active,
                }
            )

        nat_code = t.get(index, "Nationality")
        dirty_here = sum(1 for idx, _k in self.dirty if idx == index)
        orig_pos_edited = (orig_pos is not None and orig_pos != pos_val)

        return {
            "index": index,
            "pid": pid,
            "name": t.name(index),
            "shirt": t.shirt(index),
            "japanese": t.japanese(index),
            "name_limit": self._name_limit(),
            "name_slots": name_slots,
            "club": club,
            "squad_number": squad_number,
            "nationality_code": nat_code,
            "nationality_name": reference.country_name(mod, nat_code),
            "height": t.get(index, "Height"),
            "weight": t.get(index, "Weight"),
            "age": t.get(index, "Age"),
            "foot": "Left" if foot_val else "Right",
            "ovr": ovr,
            "ovr_tier": reference.tier_of(ovr),
            "original_ovr": orig_ovr if orig_ovr != ovr else None,
            "position": pos_val,
            "position_name": pos_name,
            "position_group": pos_grp,
            "position_edited": orig_pos_edited,
            "original_position_name": self._position_name(orig_pos) if orig_pos_edited else None,
            "position_names": [{"value": idx, "label": p} for idx, p in enumerate(mod.POSITION_NAMES)],
            "playable_positions": playable,
            "radar": reference.radar_axes(vals_now, pos_name),
            "original_radar": reference.radar_axes(vals_orig, pos_name) if dirty_here else None,
            "ability_groups": ability_groups,
            "bio": bio_items,
            "skills": skills_list,
            "com_styles": com_list,
            "dirty_count": dirty_here,
        }

    # ------------------------------------------------------------------ editing & undo/redo
    def _read_value(self, index: int, key: str):
        if key == "name:full":
            return self.table.name(index)
        if key == "name:shirt":
            return self.table.shirt(index)
        if key == "name:japanese":
            return self.table.japanese(index)
        return self.table.get(index, key)

    def _write_value(self, index: int, key: str, value) -> None:
        if key.startswith("name:"):
            self.table.set_name(index, **{key.split(":", 1)[1]: str(value)})
        else:
            self.table.set(index, key, int(value))

    def _mark_dirty(self, index: int, key: str) -> None:
        orig = self.originals.get((index, key))
        cur = self._read_value(index, key)
        if orig is not None and orig == cur:
            self.dirty.discard((index, key))
        else:
            self.dirty.add((index, key))
        self._refresh_row_cache(index)

    def _push_step(self, changes: list[tuple[int, str, object, object]], desc: str, coalesce: bool = False) -> None:
        if not changes:
            return
        for idx, key, old, _new in changes:
            self.originals.setdefault((idx, key), old)
        now = time.monotonic()
        if (
            coalesce
            and len(changes) == 1
            and self.undo_stack
            and self._last_coalesce is not None
        ):
            idx, key, _old, new = changes[0]
            last_idx, last_key, last_t = self._last_coalesce
            prev = self.undo_stack[-1]
            if last_idx == idx and last_key == key and (now - last_t) < 0.75 and len(prev["changes"]) == 1:
                p_idx, p_key, p_old, _p_new = prev["changes"][0]
                if p_idx == idx and p_key == key:
                    prev["changes"][0] = (p_idx, p_key, p_old, new)
                    prev["desc"] = desc
                    self._last_coalesce = (idx, key, now)
                    self.redo_stack.clear()
                    return
        self.undo_stack.append({"changes": changes, "desc": desc})
        del self.undo_stack[:-200]
        self.redo_stack.clear()
        if len(changes) == 1:
            self._last_coalesce = (changes[0][0], changes[0][1], now)
        else:
            self._last_coalesce = None

    def edit_field(self, index: int, key: str, value, coalesce: bool = False) -> dict:
        if self.table is None:
            raise ValueError("no database loaded")
        old = self._read_value(index, key)
        if not key.startswith("name:"):
            value = int(value)
        if old == value:
            return {"player": self.get_player(index), "state": self.get_state(), "changed": False}
        self._write_value(index, key, value)
        new_actual = self._read_value(index, key)
        if new_actual == old:
            return {"player": self.get_player(index), "state": self.get_state(), "changed": False}
        pname = self.table.name(index) or f"#{self.table.pid(index)}"
        clean_key = key.split(":", 1)[1] if key.startswith("name:") else key
        self._push_step([(index, key, old, new_actual)], f"{pname}: {clean_key}", coalesce=coalesce)
        self._mark_dirty(index, key)
        return {"player": self.get_player(index), "state": self.get_state(), "changed": True}

    def revert_field(self, index: int, key: str) -> dict:
        orig = self.originals.get((index, key))
        if orig is None:
            return {"player": self.get_player(index), "state": self.get_state(), "changed": False}
        return self.edit_field(index, key, orig, coalesce=False)

    def revert_player(self, index: int) -> dict:
        keys = [k for idx, k in list(self.dirty) if idx == index]
        if not keys:
            return {"player": self.get_player(index), "state": self.get_state(), "changed": False}
        changes = []
        for k in keys:
            orig = self.originals.get((index, k))
            if orig is None:
                continue
            cur = self._read_value(index, k)
            if cur != orig:
                self._write_value(index, k, orig)
                changes.append((index, k, cur, orig))
            self.dirty.discard((index, k))
        self._push_step(changes, f"Revert {self.table.name(index) or index}")
        for _i, k, _o, _n in changes:
            self._mark_dirty(index, k)
        return {"player": self.get_player(index), "state": self.get_state(), "changed": bool(changes)}

    def undo(self, active_index: int | None = None) -> dict:
        if not self.undo_stack:
            return {"ok": False, "state": self.get_state()}
        step = self.undo_stack.pop()
        self.redo_stack.append(step)
        self._last_coalesce = None
        touched = set()
        for idx, key, old, _new in step["changes"]:
            self._write_value(idx, key, old)
            self._mark_dirty(idx, key)
            touched.add(idx)
        target = active_index if active_index in touched else (next(iter(touched)) if len(touched) == 1 else active_index)
        return {
            "ok": True,
            "desc": step["desc"],
            "touched": sorted(touched),
            "player": self.get_player(target) if target is not None and 0 <= target < len(self.rows) else None,
            "state": self.get_state(),
        }

    def redo(self, active_index: int | None = None) -> dict:
        if not self.redo_stack:
            return {"ok": False, "state": self.get_state()}
        step = self.redo_stack.pop()
        self.undo_stack.append(step)
        self._last_coalesce = None
        touched = set()
        for idx, key, _old, new in step["changes"]:
            self._write_value(idx, key, new)
            self._mark_dirty(idx, key)
            touched.add(idx)
        target = active_index if active_index in touched else (next(iter(touched)) if len(touched) == 1 else active_index)
        return {
            "ok": True,
            "desc": step["desc"],
            "touched": sorted(touched),
            "player": self.get_player(target) if target is not None and 0 <= target < len(self.rows) else None,
            "state": self.get_state(),
        }

    # ------------------------------------------------------------------ bulk matrix
    def bulk_fields_info(self) -> list[dict]:
        if self.mod is None:
            return []
        bio_ranges = getattr(self.mod, "BIO_RANGES", None) or {}
        out = []
        for label in reference.bulk_fields(self.mod):
            lo, hi = reference.field_range(self.mod, label)
            if label in bio_ranges:
                lo, hi = max(lo, bio_ranges[label][0]), min(hi, bio_ranges[label][1])
            out.append({"label": label, "min": lo, "max": hi})
        return out

    def bulk_apply(
        self,
        field: str,
        op: str,
        amount: int,
        indexes: list[int] | None = None,
        active_index: int | None = None,
    ) -> dict:
        if self.table is None:
            raise ValueError("no database loaded")
        targets = sorted(set(indexes if indexes is not None else self.checked))
        if not targets:
            return {"changed_players": 0, "state": self.get_state()}
        info = {f["label"]: (f["min"], f["max"]) for f in self.bulk_fields_info()}
        lo, hi = info.get(field, reference.field_range(self.mod, field))
        changes = []
        for idx in targets:
            old = self.table.get(idx, field)
            new = amount if op == "set" else (old + amount if op == "add" else old - amount)
            new = max(lo, min(hi, int(new)))
            if new == old:
                continue
            self.table.set(idx, field, new)
            changes.append((idx, field, old, new))
        self._push_step(changes, f"Bulk {op} {field} ({len(targets)})")
        for idx, fld, _o, _n in changes:
            self._mark_dirty(idx, fld)
        return {
            "changed_players": len(changes),
            "total_targeted": len(targets),
            "player": self.get_player(active_index) if active_index is not None and 0 <= active_index < len(self.rows) else None,
            "state": self.get_state(),
        }

    # ------------------------------------------------------------------ compare
    def compare_players(self, index_a: int, index_b: int) -> dict:
        return {
            "a": self.get_player(index_a),
            "b": self.get_player(index_b),
        }

    # ------------------------------------------------------------------ save / revert / backups
    def _edited_values(self) -> dict[int, dict[str, object]]:
        edits: dict[int, dict[str, object]] = {}
        for i, key in sorted(self.dirty):
            pid = self.table.pid(i)
            edits.setdefault(pid, {})[key] = self._read_value(i, key)
        return edits

    @staticmethod
    def _reads_back(table, pid: int, fields: dict[str, object]) -> bool:
        rows = table.find_by_pid(pid) if hasattr(table, "find_by_pid") else table.find(str(pid))
        for i in rows:
            if all(
                (
                    table.name(i) if k == "name:full" else
                    table.shirt(i) if k == "name:shirt" else
                    table.japanese(i) if k == "name:japanese" else
                    table.get(i, k)
                ) == v
                for k, v in fields.items()
            ):
                return True
        return False

    def save(self) -> dict:
        if self.table is None:
            raise ValueError("no database loaded")
        if not self.dirty:
            return {"ok": True, "written": [], "failed": [], "nothing_to_save": True, "state": self.get_state()}

        edits = self._edited_values()
        backup_dir = settings.backups_dir()
        written, failed = [], []
        others = self.mod.database_cpks(self.game) if self.game else []

        jobs = []
        for path in [self.source] + [p for p in others if p != self.source]:
            name = os.path.basename(path)
            try:
                db = self.mod.Cpk(path)
                table = db.read_table("Player")
                if hasattr(table, "build_pid_index"):
                    table.build_pid_index()
            except KeyError:
                continue
            except (OSError, ValueError) as exc:
                failed.append(f"{name}: {type(exc).__name__}: {exc}")
                continue

            hit = 0
            for pid, fields in edits.items():
                rows = table.find_by_pid(pid) if hasattr(table, "find_by_pid") else table.find(str(pid))
                for i in rows:
                    hit += 1
                    for key, value in fields.items():
                        if key.startswith("name:"):
                            table.set_name(i, **{key.split(":", 1)[1]: value})
                        else:
                            table.set(i, key, value)
            if hit:
                jobs.append((path, db, table, hit))

        for path, db, table, hit in jobs:
            name = os.path.basename(path)
            if not os.access(path, os.W_OK):
                failed.append(f"{name}: not writable")
                continue
            try:
                db.patch("Player", table.to_payload(), backup_dir=backup_dir)
                back = self.mod.Cpk(path).read_table("Player")
                if hasattr(back, "build_pid_index"):
                    back.build_pid_index()
            except (OSError, KeyError, ValueError) as exc:
                failed.append(f"{name}: {type(exc).__name__}: {exc}")
                continue
            wrong = [pid for pid, fields in edits.items() if not self._reads_back(back, pid, fields)]
            if wrong:
                failed.append(f"{name}: {len(wrong)} player(s) did not read back")
            else:
                written.append(f"{name} ({hit})")

        if not jobs:
            return {
                "ok": False,
                "written": [],
                "failed": failed or ["no database copy carries these players"],
                "state": self.get_state(),
            }

        exes = VINTAGES[self.vintage]["exe"]
        exes = exes if isinstance(exes, tuple) else (exes,)
        running = any(
            subprocess.run(["pgrep", "-f", exe], capture_output=True).returncode == 0
            for exe in exes
        )

        if failed:
            return {
                "ok": False,
                "written": written,
                "failed": failed,
                "game_running": running,
                "state": self.get_state(),
            }

        report_rows = []
        for i, key in sorted(self.dirty):
            pid = self.table.pid(i)
            was = self.originals.get((i, key), "?")
            now = edits.get(pid, {}).get(key, "?")
            report_rows.append((pid, key, was, now))
        report_path = _backups.write_change_report(
            backup_dir, VINTAGES[self.vintage]["label"], written, report_rows
        )

        saved_indexes = sorted({i for i, _k in self.dirty})
        self.dirty.clear()
        self.originals.clear()
        self._last_coalesce = None
        for idx in saved_indexes:
            self._refresh_row_cache(idx)

        pruned = _backups.prune_backups(backup_dir, settings.load()["max_backups"])
        edit_saves = (
            settings.edit_save_files()
            if getattr(self.mod, "EDIT_SAVE", True)
            else []
        )
        return {
            "ok": True,
            "written": written,
            "failed": [],
            "players_saved": len(edits),
            "backup_dir": backup_dir,
            "pruned": pruned,
            "report_path": report_path,
            "game_running": running,
            "edit_saves": edit_saves,
            "state": self.get_state(),
        }

    def revert_all(self, active_index: int | None = None) -> dict:
        if self.table is None:
            raise ValueError("no database loaded")
        table = self.mod.Cpk(self.source).read_table("Player")
        if hasattr(table, "build_pid_index"):
            table.build_pid_index()
        self.table = table
        self.dirty.clear()
        self.originals.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._last_coalesce = None
        self.rows = self._build_rows()
        idx = active_index if active_index is not None and 0 <= active_index < len(self.rows) else self._first_named_index()
        return {
            "state": self.get_state(),
            "player": self.get_player(idx) if idx is not None else None,
        }

    def list_backups(self) -> dict:
        bdir = settings.backups_dir()
        bases = _backups.backup_list(bdir)
        items = []
        for base in bases[:100]:
            try:
                with open(base + ".json", encoding="utf-8") as f:
                    meta = json.load(f)
            except (OSError, ValueError):
                continue
            items.append(
                {
                    "base": base,
                    "name": os.path.basename(base),
                    "kind": meta.get("kind", ""),
                    "cpk": meta.get("cpk", ""),
                    "cpk_name": os.path.basename(meta.get("cpk", "")),
                    "table": meta.get("table", ""),
                    "stamp": meta.get("stamp", ""),
                    "mode": meta.get("mode", "whole"),
                    "file_size": meta.get("file_size", 0),
                }
            )
        reports = []
        if os.path.isdir(bdir):
            for fname in sorted(os.listdir(bdir), reverse=True):
                if fname.startswith("changes-") and fname.endswith(".txt"):
                    reports.append({"name": fname, "path": os.path.join(bdir, fname)})
        return {"backup_dir": bdir, "backups": items, "reports": reports[:50]}

    def read_change_report(self, path: str) -> dict:
        bdir = os.path.abspath(settings.backups_dir())
        target = os.path.abspath(path)
        if not target.startswith(bdir + os.sep):
            raise ValueError("path outside backups directory")
        with open(target, encoding="utf-8") as f:
            return {"path": target, "content": f.read()}

    def restore_backup(self, base: str) -> dict:
        meta = _backups.restore_backup(base)
        reloaded = None
        if self.source and os.path.abspath(meta.get("cpk", "")) == os.path.abspath(self.source):
            reloaded = self.revert_all()
        return {
            "restored": meta,
            "reloaded": reloaded is not None,
            "state": self.get_state(),
        }
