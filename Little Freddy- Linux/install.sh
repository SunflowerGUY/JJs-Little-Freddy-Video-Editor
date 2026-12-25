#!/usr/bin/env bash
# Little Freddy Video Editor -- Linux installer (Linux Mint, Ubuntu, Debian and their relatives).
#
# Run it from this folder with:   bash install.sh
#
# What it does:
#   1. Installs ffmpeg (with ffprobe), Python's window toolkit and paplay (for
#      Freddy's voice in Help > About) from your distribution, using apt
#      (asks for your password).
#   2. Creates a private Python environment in this folder (.venv) with the two
#      add-ons the app uses, CustomTkinter and Pillow. Newer Mint/Ubuntu versions
#      don't allow pip to install into the system Python, so this keeps it tidy.
#   3. Adds "Little Freddy Video Editor" to your applications menu (and a desktop icon).
#
# Safe to run again: it just refreshes everything.

set -euo pipefail

APP_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$APP_DIR"

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }

# Run straight from a network share (15 Nov 2026, Adrian): the share's path has a ":"
# in it (smb-share:server=...), and Python refuses to make its .venv there. The app
# belongs in the home folder anyway, so stop here and say how, before anything is installed.
case "$APP_DIR" in
    *:*|/run/user/*/gvfs/*)
        echo
        echo "This folder is on a network share:"
        echo "    $APP_DIR"
        echo "Little Freddy can't be installed there. Copy it to your home folder first:"
        echo
        echo "    mkdir -p ~/\"Little Freddy\""
        echo "    cp -r \"$APP_DIR/.\" ~/\"Little Freddy\"/"
        echo "    cd ~/\"Little Freddy\""
        echo "    bash install.sh"
        echo
        exit 1
        ;;
esac

if ! command -v apt-get >/dev/null 2>&1; then
    echo "This installer uses apt (Mint, Ubuntu, Debian)."
    echo "On other Linux versions, install these yourself, then run this script again:"
    echo "  ffmpeg, python3, python3-tk, python3-venv, pulseaudio-utils (paplay)"
    exit 1
fi

say "Installing ffmpeg and Python's window toolkit (your password may be needed)"
sudo apt-get update
sudo apt-get install -y ffmpeg python3 python3-tk python3-venv fonts-dejavu-core pulseaudio-utils

say "Creating the app's Python environment in: $APP_DIR/.venv"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install --upgrade customtkinter pillow tkinterdnd2 numpy scipy

chmod +x run.sh

say "Adding Little Freddy Video Editor to the applications menu"
# The icon goes into the icon theme under its own name; the menu refers to it
# by that name, not by a file path (the desktop caches icons by path). The file
# is called lf_app_icon.png so it can't clash with FFmpeg Toolkit's or
# FFmpeg Core Tools' icons.
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
mkdir -p "$ICON_DIR"
cp -f lf_app_icon.png "$ICON_DIR/little-freddy.png"
touch "$HOME/.local/share/icons/hicolor"
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true

DESKTOP_ENTRY="[Desktop Entry]
Type=Application
Name=Little Freddy Video Editor
Comment=Crop, stretch, resize, colour, trim and normalise video with ffmpeg
Exec=\"$APP_DIR/run.sh\"
Icon=little-freddy
Terminal=false
Categories=AudioVideo;Video;
StartupNotify=true
StartupWMClass=Little-freddy"

MENU_DIR="$HOME/.local/share/applications"
mkdir -p "$MENU_DIR"
printf '%s\n' "$DESKTOP_ENTRY" > "$MENU_DIR/little-freddy.desktop"
chmod +x "$MENU_DIR/little-freddy.desktop"
update-desktop-database "$MENU_DIR" >/dev/null 2>&1 || true

DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESKTOP_DIR" ]; then
    printf '%s\n' "$DESKTOP_ENTRY" > "$DESKTOP_DIR/little-freddy.desktop"
    chmod +x "$DESKTOP_DIR/little-freddy.desktop"
    # Mint/Ubuntu only launch desktop icons marked as trusted.
    gio set "$DESKTOP_DIR/little-freddy.desktop" metadata::trusted true >/dev/null 2>&1 || true
fi

say "Checking the install"
ffmpeg -hide_banner -version | head -n 1
.venv/bin/python -c "import tkinter, customtkinter, PIL; print('Python add-ons OK (Tk', tkinter.TkVersion, ')')"
.venv/bin/python -c "import tkinterdnd2" 2>/dev/null && echo "tkinterdnd2 OK (drag and drop)" || echo "tkinterdnd2 missing: everything works except dropping a video on the preview"
command -v paplay >/dev/null 2>&1 && echo "paplay OK (Freddy can talk)" || echo "paplay not found: Help > About will play Freddy without sound"

say "Done! Start Little Freddy from the applications menu, the desktop icon, or:  ./run.sh"
