# PESForge Architecture (v2.0)

PESForge v2.0 separates binary codec logic, persistent session state, and the desktop UI into clean layers with zero GUI toolkit dependencies inside the Python core.

## Directory Layout

```
pesforge/
├── __init__.py
├── __main__.py              # Launches Tauri binary or delegates to CLI
├── data/
│   ├── countries.json       # Nationality ID <-> name table
│   └── pesdb_maps.json      # Vendor skill, playing style, and ability mappings
├── core/
│   ├── backups.py           # Region/whole-file backups, restore, pruning, change reports
│   ├── bitfields.py         # Byte-slice LSB bit_get / bit_set codec
│   ├── config.py            # JSON config (~/.config/pesforge/config.json) & recent DBs
│   ├── cpk.py               # CRI CPK streaming seek-based reader & surgical writer
│   ├── detect.py            # Byte-accurate format & install-root auto-detection
│   ├── reference.py         # Attribute groups, 6-axis radar groups, tier bands, bio ranges
│   ├── theme.py             # 4 palettes (amber, crimson, ice, pitch) x Dark/Light + WCAG contrast
│   └── wesys.py             # Shared WESYS zlib payload pack/unpack for PES 2015–2019
├── formats/
│   ├── _classic.py          # Shared option-file base for PES 5 & PES 6
│   ├── _common.py           # Shared player table helpers & PidIndexMixin (O(1) PID lookup)
│   ├── maps.py              # Ability/skill/style lookup helpers backed by pesdb_maps.json
│   ├── pes5.py              # KONAMI-WIN32PES5OPT codec + MD5 signature/block checksums
│   ├── pes6.py              # KONAMI-WIN32PES6OPT codec + checksums
│   ├── pes2015.py           # PES 2015 CPK tables (Players, Teams, Coaches, Assignments)
│   ├── pes2019.py           # PES 2019 CPK tables
│   └── pes2021.py           # PES 2021 / SP Football Life CPK + EDIT00000000 note check
├── rpc/
│   ├── __main__.py          # Entry point: python3 -m pesforge.rpc
│   ├── server.py            # Newline-delimited JSON-RPC 2.0 server over stdin/stdout
│   └── session.py           # Persistent EditorSession: undo/redo, filtering, bulk, save
└── cli/
    ├── main.py              # Unified CLI router (`pesforge-cli`)
    ├── pes2015.py           # PES 2015 CLI commands
    └── pes2021.py           # PES 2021 CLI commands

desktop/
├── src/                     # React 19 + TypeScript + Tailwind CSS v4 frontend
│   ├── App.tsx              # Main studio layout, keyboard shortcuts, state sync
│   ├── api.ts               # Tauri IPC wrapper over the Python JSON-RPC bridge
│   ├── types.ts             # Shared TypeScript interfaces matching Session payloads
│   └── components/          # Header, WelcomeHub, RosterPane, EditorPane, BatchBar,
│                            # StatRadar, PitchMap, CommandPalette, CompareModal,
│                            # BackupsModal, StatusFooter
└── src-tauri/               # Tauri 2 + Rust shell
    ├── tauri.conf.json      # Window defaults, bundle targets, bundled python/pesforge
    └── src/
        ├── main.rs          # Tauri setup, file dialogs, --db / PESFORGE_DB startup arg
        └── sidecar.rs       # Spawns persistent `python3 -m pesforge.rpc` child process
```

## Runtime Data Flow

1. **Tauri / Rust Shell (`desktop/src-tauri`):** Starts the native WebKitGTK window and spawns one persistent `python3 -m pesforge.rpc` background process over stdin/stdout pipes. Rust resolves `pesforge` either from the workspace (`PESFORGE_HOME` / dev tree) or from bundled app resources (`python/pesforge` in `.AppImage`/`.deb`/`.rpm` bundles).
2. **React Studio UI (`desktop/src`):** Sends typed commands through Tauri's `rpc_call` command. Player lists use row virtualization (`@tanstack/react-virtual`) so 26,000+ players stay fluid without loading full record dicts upfront; only the active player fetches full attribute/bio/skill detail via `get_player`.
3. **Python Session (`pesforge/rpc/session.py`):** Holds decoded `PlayerTable` bytes in memory, maintains O(1) PID lookup (`PidIndexMixin`), undo/redo stacks (with 750 ms text coalescing), staged multi-player edits, backups, and atomic writes back to `.cpk` payloads or option files.

## Surgical Writes & Backups

- **CPK databases (PES 2015, PES 2019, PES 2021 / SP Football Life):** Edits patch only modified table payloads inside existing CPK slot bounds rather than rebuilding multi-gigabyte archives. Whole-file backups are saved for small databases, while giant archives (`> 10 MiB`, such as `dt10.cpk` / `dt10_x64.cpk`) back up only the byte regions about to be overwritten, paired with a human-readable `.txt` change report.
- **Classic Option Files (PES 5, PES 6):** Modified decrypted player records automatically recompute KONAMI block checksums and file signatures before writing, with pre-write backups stored cleanly alongside metadata.
