<div align="center">

<img src="assets/pesforge-logo.svg" width="108" height="108" alt="PESForge Studio emblem" />

# PESForge Studio

**Cross-era Pro Evolution Soccer player & club database editor for Linux**

[![CI](https://github.com/Binz120/pesforge/actions/workflows/ci.yml/badge.svg)](https://github.com/Binz120/pesforge/actions/workflows/ci.yml)
![Version](https://img.shields.io/badge/version-2.0.0-f0a63f?style=flat-square&labelColor=1a1511)
![Stack](https://img.shields.io/badge/Tauri%202-React%20%2B%20Rust%20%2B%20Python-f0a63f?style=flat-square&labelColor=1a1511)
![Python](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-ab937c?style=flat-square&labelColor=1a1511)
![Linux](https://img.shields.io/badge/Linux-AppImage%20%7C%20.deb%20%7C%20.rpm-ab937c?style=flat-square&labelColor=1a1511)

Reads and surgically patches **PES 5**, **PES 6**, **PES 2015**, **PES 2019**, and **PES 2021 / SP Football Life** databases natively on Linux — no WINE tools, no temporary CPK unpacks, and zero third-party Python dependencies.

</div>

---

<p align="center">
  <img src="docs/screenshot-dark.png" width="100%" alt="PESForge Studio workspace" />
</p>

## Supported Formats

| Era / Release | Container / File | Write Mode & Safety |
|---|---|---|
| **SP Football Life / PES 2021** | CRI CPK (`@UTF` + `WESYS`) + `EDIT00000000` detection | Zero-rebuild surgical slot patching + whole/region backups & `.txt` diff |
| **PES 2019** | CRI CPK (`dt10_x64.cpk` + mounted packs via `DpFileList.bin`) | Lazy seek streaming + surgical slot patching + region backups |
| **PES 2015** | CRI CPK (`dt10.cpk` + mounted packs) | Lazy seek streaming + Players, Teams, Coaches & Assignments |
| **PES 6** | Classic option file (`KONAMI-WIN32PES6OPT`) | Automatic KONAMI block checksums & file signature recomputation |
| **PES 5** | Classic option file (`KONAMI-WIN32PES5OPT`) | Automatic KONAMI block checksums & file signature recomputation |

---

## Features

- **Modern Tauri 2 Studio UI:** Virtualized 26,000+ player roster, multi-tier OVR shield, live **6-axis PES Stat Hexagon SVG Radar** with pre-edit ghost overlay, interactive **Pitch Compatibility Map**, and offline bundled typography (*Space Grotesk*, *Plus Jakarta Sans*, *JetBrains Mono*).
- **Workflow & Batch Power:** `Ctrl+K` Command Palette, full Undo/Redo with keystroke coalescing, side-by-side Player Compare modal, multi-player Batch Edit Bar (set, add delta, scale %, country, foot, skills), and per-field/per-player revert.
- **Zero-Rebuild Surgical Writes:** Modifies only changed table byte ranges inside multi-gigabyte CPKs, paired with automatic timestamped backups, one-click In-App Restore, and readable change reports.
- **4 Contrast-Verified Palettes:** `amber`, `crimson`, `ice`, and `pitch` across **Dark** and **Light** modes (syncing with your desktop color-scheme preference).
- **Scriptable Terminal CLI (`pesforge-cli`):** Search, inspect, edit, export/import CSV/TSV, transfer squads, and manage backups directly from the shell.

<details>
<summary><b>Welcome Hub Screenshot</b> — auto-discovered installs, drag-and-drop probing, and recent databases</summary>
<br />
<p align="center">
  <img src="docs/screenshot-welcome.png" width="100%" alt="PESForge Welcome Hub" />
</p>
</details>

---

## Quick Start

### Desktop App
```sh
./bin/pesforge                         # Launch Tauri desktop app
./bin/pesforge --db /path/to/file.cpk  # Open a CPK, option file, or install folder directly
./bin/pesforge --dev                   # Vite hot-reload + Tauri dev shell
```

### User-Local Desktop Integration
```sh
./install.sh
```
Installs `pesforge` and `pesforge-cli` launchers to `~/.local/bin/` along with desktop icons and app-launcher integration.

### Terminal CLI
```sh
./bin/pesforge-cli --help
./bin/pesforge-cli 2021 --find "Messi"
./bin/pesforge-cli 2021 --show "Messi"
./bin/pesforge2015 --find "Rooney"
./bin/pesforge --cli 2021 --find "Ronaldo"
```

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+K` | Open Command Palette (jump to player or trigger actions) |
| `Ctrl+F` | Focus Roster Search |
| `Ctrl+S` | Save staged changes to database |
| `Ctrl+Z` | Undo last edit |
| `Ctrl+Shift+Z` / `Ctrl+Y` | Redo undone edit |
| `ArrowUp` / `ArrowDown` | Step focused numeric stat by `±1` (`Shift` = `±5`) |

---

## Building from Source

**Requirements:**
- Python `3.10+` (standard library only — zero pip packages required)
- Node.js `20+` & npm
- Rust toolchain + Linux WebKitGTK 4.1 (`libwebkit2gtk-4.1-dev` on Debian/Ubuntu, `webkit2gtk-4.1` on Arch, `webkit2gtk4.1-devel` on Fedora)

```sh
cd desktop && npm install
npx tauri build --no-bundle                 # Builds desktop/src-tauri/target/release/pesforge
npx tauri build --bundles deb,rpm,appimage  # Cross-distro Linux packages
```

---

## Verification & Documentation

```sh
./bin/check                               # Python codecs, synthetic fixtures, JSON-RPC & Vite build
```

- [Architecture Overview](docs/ARCHITECTURE.md) — module boundaries, JSON-RPC protocol, and write-safety invariants
- [Testing & Synthetic Fixtures](docs/testing.md) — test suite coverage and CI packaging
- [Issues & Bug Reports](https://github.com/Binz120/pesforge/issues)
