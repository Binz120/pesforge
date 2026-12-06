# PESForge

A fast Linux desktop player database editor and CLI toolkit for five eras of Pro Evolution Soccer: **PES 5**, **PES 6**, **PES 2015**, **PES 2019**, and **PES 2021 / SP Football Life**.

No Windows WINE tools, no temporary CPK extractions, and zero hand-maintained dependency chains — **PESForge v2.0** pairs a clean Python binary-codec backend over persistent stdio JSON-RPC with a modern **Tauri 2 + React + TypeScript + Tailwind CSS** desktop application built for cross-distro Linux communities (`.AppImage`, `.deb`, `.rpm`, and local binary).

![PESForge v2.0 Studio](docs/screenshot-dark.png)

## Highlights

- **Five Supported PES Eras:** Auto-detects database format by reading file headers and byte signatures directly (`KONAMI-WIN32PES5OPT`, `KONAMI-WIN32PES6OPT`, CRI `@UTF` + `WESYS` CPKs for PES 2015, 2019, and 2021 / SP Football Life).
- **Zero-Rebuild Surgical CPK Saves:** Edits patch modified table payloads directly inside existing CPK slot bounds instead of rewriting multi-gigabyte archives.
- **Persistent JSON-RPC Engine (`python3 -m pesforge.rpc`):** Keeps decoded tables in memory with O(1) PID indexing (`PidIndexMixin`), virtualized 26,000+ player roster queries, full Undo/Redo (`Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+Y`), multi-player bulk edits, side-by-side player comparison, and change reports.
- **Modern Studio UI:**
  - Drag-and-drop **Welcome Hub** with auto-discovered game installs and recent databases
  - **6-axis Stat Radar** (`ATK / TEC / PAS / DEF / PHY / SPD`) & interactive **Pitch Compatibility Map**
  - **Command Palette (`Ctrl+K`)** for instant player jumps and editor actions
  - **Batch Edit Bar** for multi-selected players (set value, add delta, scale %, set country/foot/skills, or stage edits across players)
  - **Safe Backups Modal** with timestamped backup history, human-readable `.txt` change reports, and one-click restore
  - **4 Contrast-Verified Palettes (`amber`, `crimson`, `ice`, `pitch`) x Dark/Light modes**
- **Scriptable CLI (`pesforge-cli` / `pesforge2015`):** Full terminal inspection, editing, CSV/TSV export/import, squad transfers, and backup management.

![PESForge Welcome Hub](docs/screenshot-welcome.png)

## Quick Start

### Launch Desktop App
```sh
./bin/pesforge                         # Launch Tauri desktop app
./bin/pesforge --db /path/to/file.cpk  # Open directly to a CPK, option file, or game folder
./bin/pesforge --dev                   # Run Vite dev server + Tauri window for UI development
```

### Install Desktop Entry (User-local)
```sh
./install.sh
```
This installs `pesforge` and `pesforge-cli` wrappers into `~/.local/bin/` along with desktop icons and `.desktop` launcher integration.

### CLI Usage
```sh
./bin/pesforge-cli --help
./bin/pesforge-cli 2021 --find "Messi"
./bin/pesforge-cli 2021 --show "Messi"
./bin/pesforge2015 --find "Rooney"
./bin/pesforge --cli 2021 --find "Ronaldo"
```

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+K` | Open Command Palette (jump to player or trigger actions) |
| `Ctrl+F` | Focus Roster Search |
| `Ctrl+S` | Save staged changes to game database |
| `Ctrl+Z` | Undo last edit |
| `Ctrl+Shift+Z` / `Ctrl+Y` | Redo undone edit |
| `ArrowUp` / `ArrowDown` | Step focused numeric field by ±1 (`Shift` = ±5) |

## Building from Source

Requirements:
- Python 3.10+ (stdlib only — zero third-party Python dependencies)
- Node.js 20+ & npm
- Rust toolchain + Linux WebKitGTK 4.1 (`libwebkit2gtk-4.1-dev` on Debian/Ubuntu, `webkit2gtk-4.1` on Arch, `webkit2gtk4.1-devel` on Fedora)

```sh
# 1. Install frontend dependencies
cd desktop && npm install

# 2. Build local release binary (outputs desktop/src-tauri/target/release/pesforge)
npx tauri build --no-bundle

# Or build cross-distro packages (.AppImage, .deb, .rpm) on Ubuntu/CI:
npx tauri build --bundles deb,rpm,appimage
```

## Verification & Benchmarks

Run the full verification suite:
```sh
./bin/check
```

Look inside [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for module boundaries and [docs/testing.md](docs/testing.md) for details on synthetic 5-era binary fixtures, JSON-RPC round-trip checks, and CI packaging.

## Links

- Repository: [github.com/Binz120/pesforge](https://github.com/Binz120/pesforge)
- Issues & Bug Reports: [github.com/Binz120/pesforge/issues](https://github.com/Binz120/pesforge/issues)
