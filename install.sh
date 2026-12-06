#!/usr/bin/env bash
# Install PESForge for the current user on any Linux desktop (no root required).
#
#   ./install.sh              link launchers, install icons and .desktop entry
#   ./install.sh --uninstall  remove launchers and .desktop entry (config & backups kept)
set -uo pipefail

here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
BIN="$HOME/.local/bin"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONBASE="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor"

LAUNCHER="$BIN/pesforge"
LAUNCHER_CLI="$BIN/pesforge-cli"
LAUNCHER2015="$BIN/pesforge2015"
DESKTOP="$APPS/dev.pesforge.studio.desktop"

OLD_GTK_LAUNCHER="$BIN/pesforge-gtk4"
OLD_DESKTOP="$APPS/pesforge.desktop"
OLD_GTK_DESKTOP="$APPS/pesforge-gtk4.desktop"

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$LAUNCHER" "$LAUNCHER_CLI" "$LAUNCHER2015" "$DESKTOP" \
        "$OLD_GTK_LAUNCHER" "$OLD_DESKTOP" "$OLD_GTK_DESKTOP"
  for s in 16 32 48 64 128 256 512; do
    rm -f "$ICONBASE/${s}x${s}/apps/pesforge.png"
  done
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" 2>/dev/null || true
  echo "removed launchers and desktop entry (config and backups left in place)"
  exit 0
fi

mkdir -p "$BIN" "$APPS"
rm -f "$OLD_GTK_LAUNCHER" "$OLD_DESKTOP" "$OLD_GTK_DESKTOP"

for name in pesforge pesforge-cli pesforge2015; do
  chmod +x "$here/bin/$name" 2>/dev/null || true
  ln -sf "$here/bin/$name" "$BIN/$name" 2>/dev/null || cp "$here/bin/$name" "$BIN/$name"
  chmod +x "$BIN/$name" 2>/dev/null || true
done

for s in 16 32 48 64 128 256 512; do
  mkdir -p "$ICONBASE/${s}x${s}/apps"
  if command -v magick >/dev/null 2>&1; then
    magick "$here/assets/pesforge.png" -resize "${s}x${s}" "$ICONBASE/${s}x${s}/apps/pesforge.png"
  else
    cp "$here/assets/pesforge.png" "$ICONBASE/${s}x${s}/apps/pesforge.png"
  fi
done

cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=PESForge
GenericName=PES Database Editor
Comment=Edit players and clubs in five PES releases
Exec=$LAUNCHER
TryExec=$LAUNCHER
Icon=pesforge
StartupWMClass=dev.pesforge.studio
Terminal=false
Categories=Game;Utility;
Keywords=pes;pesdb;football;pes2021;pes2019;pes2015;pes5;pes6;editor;
StartupNotify=true
EOF
chmod 644 "$DESKTOP"

command -v desktop-file-validate >/dev/null 2>&1 && desktop-file-validate "$DESKTOP" || true
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS" 2>/dev/null || true

echo "installed:"
echo "  app      : $LAUNCHER"
echo "  cli      : $LAUNCHER_CLI"
echo "  pes2015  : $LAUNCHER2015"
echo "  menu     : $DESKTOP"
