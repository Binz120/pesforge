# Testing Notes (v2.0)

`bin/check` runs the full verification suite: Python unit/integration tests, synthetic 5-vintage codec round-trips, JSON-RPC session checks, 26,395-player performance benchmarks, and the TypeScript/Vite production frontend build.

## Running

```sh
./bin/check                   # Python test suite + frontend TypeScript/Vite build
python3 tests/run_all.py      # Python codec, CLI, JSON-RPC, and benchmark suite
python3 tests/fixtures.py     # Build & re-validate standalone synthetic fixtures
cd desktop && npm run build   # Type-check (tsc --noEmit) and Vite production bundle
cd desktop/src-tauri && cargo check   # Rust Tauri sidecar & IPC compile check
python3 -m pesforge.core.detect --check  # Probe installed games on this host
```

## Synthetic Fixtures vs Real Installs

`tests/fixtures.py` constructs deterministic binary databases directly from the codec specs with **no copyrighted game files required**:

- **PES 5 / PES 6:** Synthetic `KONAMI-WIN32PES5OPT` / `KONAMI-WIN32PES6OPT` option files with valid signatures and block checksums.
- **PES 2015 / PES 2019 / PES 2021:** Synthetic CRI CPK containers with `@UTF` tables and `WESYS` zlib-compressed table payloads, plus independent `validate_cpk()` verification.
- **Mislabeled & Stub Containers:** Edge cases testing content-based detection over filename suffixes and missing player tables.

Tests targeting local game installations (`~/Games/sp-football-life-2026`, `PES2015`, `PES2019`, etc.) report `skip ...: no game database (...)` when no game files are present on the machine; synthetic, JSON-RPC, vendor-map, theme, and performance tests always run cleanly in CI.

## CI

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs `./bin/check` on pull requests and pushes, plus cross-distro Linux Tauri packaging builds.
