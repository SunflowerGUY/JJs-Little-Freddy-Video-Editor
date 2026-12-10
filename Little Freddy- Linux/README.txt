Little Freddy Video Editor for Linux
====================================

Made for: Linux Mint, Ubuntu, Debian (anything that uses apt).

A full-screen video editor with a large live preview: crop (with the mouse),
stretch, resize, Warmer/Cooler and colour, rotate/flip, sharpen, denoise,
fades, trimming, and FFmpeg Toolkit's Audio Accessibility options -- all done
in ONE ffmpeg pass, so the picture is only compressed once.


INSTALL (once)
--------------
1. Copy this whole folder to your home folder, for example:
       /home/yourname/Little Freddy
   (Keep everything together. The app saves its settings in this folder, and
   Freddy -- Ffffreddy.mp4 -- has to stay next to the app for Help > About,
   with jj_about_coffee_ctk.py and cup-of-coffee.png for its coffee card,
   freddy-finish.mp3 for the sound when a save finishes, carbon_band.png
   for the Subtitle Band, black_levels_parade.png for the Black Levels (i)
   window, gamma_curves.png for the Gamma Adjust (i) window, the ARTWORK folder for the subtitle timing buttons,
   jj_ffmpeg_info_ctk.py and jj_problem_report_ctk.py for the Help menu (Freddy won't start without it), and
   Little Freddy Help.html for F1.)

2. Open the folder in the file manager, right-click an empty space and choose
   "Open in Terminal". Then run:

       bash install.sh

   It asks for your password, installs ffmpeg and a few Python parts, and adds
   "Little Freddy Video Editor" to the applications menu and the desktop.
   Takes a few minutes. It's safe to run again at any time.

   Little Freddy installs separately from FFmpeg Toolkit and FFmpeg Core Tools,
   so you can keep all three. Use a different folder for each.


START THE APP
-------------
- Applications menu -> Sound & Video -> Little Freddy Video Editor, or
- double-click the Little Freddy icon on the desktop, or
- in a terminal in this folder:   ./run.sh

The app opens maximised. F11 switches to true full screen; Esc leaves it.


NEW VERSIONS
------------
Help > About has the "Buy us a coffee" card in it (4 Nov 2026); there's no
separate Support window any more.

Drop the new "LITTLE FREDDY_v….-L.py" (and the new Little Freddy Help.html)
into this folder. The launcher always runs the newest version, so nothing
else needs changing. You can delete old ones.


DIFFERENCES FROM WINDOWS
------------------------
- "Launch Log Info", Open Folder and Preview Clip use your system's own text
  editor, file manager and video player (through xdg-open).
- Freddy's voice in Help > About plays through paplay (installed by install.sh).
- Fonts are DejaVu Sans / DejaVu Sans Mono instead of Segoe UI / Consolas.


BUILD A LINUX PROGRAM (OPTIONAL)
--------------------------------
Not needed to use the app -- run.sh runs the .py file directly. To make a
single self-contained program instead, in a terminal in this folder:

    .venv/bin/python -m pip install pyinstaller
    sudo apt install -y binutils
    .venv/bin/python -m PyInstaller --noconfirm --onefile --windowed \
        --name "LITTLE FREDDY_v3-3-L" --collect-data customtkinter --collect-all tkinterdnd2 \
        --add-data "Ffffreddy.mp4:." --add-data "freddy-finish.mp3:." \
        --add-data "cup-of-coffee.png:." --add-data "carbon_band.png:." \
        --add-data "black_levels_parade.png:." --add-data "gamma_curves.png:." \
        --add-data "ARTWORK/Pale Blue Buttons:Pale Blue Buttons" \
        "LITTLE FREDDY_v3-3-L.py"

The result is "dist/LITTLE FREDDY_v3-3-L" (Linux programs have no .exe).
- It uses the ffmpeg that install.sh installed; ffmpeg isn't bundled inside it.
- A program built on one Mint/Ubuntu version runs on that version and newer,
  so build on the oldest version you want to support.
- The menu and desktop icons still start run.sh, not the built program.


PROBLEMS?
---------
When the app is started from the menu or desktop, any error messages are saved to:
    ~/.cache/little-freddy.log
Start it with ./run.sh in a terminal to see them live instead.


UNINSTALL
---------
Delete this folder, plus:
    ~/.local/share/applications/little-freddy.desktop
    ~/.local/share/icons/hicolor/256x256/apps/little-freddy.png
    the little-freddy.desktop icon on your desktop
ffmpeg itself can stay (other programs use it), or remove it with:
    sudo apt remove ffmpeg
