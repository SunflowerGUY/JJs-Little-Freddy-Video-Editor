# Little Freddy Video Editor 🎬✂️

**Version 4.1** — 12 December 2026. See the [changelog](CHANGELOG.md) for every version.

A dark-themed, full-screen video editor for [FFmpeg](https://ffmpeg.org), built with Python and CustomTkinter, for **Windows** and **Linux**.

Little Freddy Video Editor grew out of the **Basic Video Editor** in FFmpeg Core Tools. It keeps that tool's crop/stretch, gamma and basics, puts them beside a **large live preview** that fills the screen, and adds Warmer/Cooler, free cropping with the mouse, separate Stretch and Resize, rotate/flip, sharpening, denoise, fades, trimming and sound controls. Every change is made in **one FFmpeg pass**, so the picture is only compressed once.

---

## 📸 Screenshot

**The Colour Workspace — v4.0** (Split view: before on the left, warmer on the right; the Scopes stay in view beside the picture, with the colour sliders at the right). The film is *Saturday Matinee*, a made-up test film.
![The Colour Workspace](screenshots/Screenshot-v4-0-W.png)

---

## ✨ How it works

1. **Open a film** from the **Projects** window (at startup, or **Ctrl+O**): **New Project** chooses one, or **Open** carries on with one you've worked on. A frame appears in the preview.
2. **Make your changes** on the tool tabs at the right and in the COLOUR and AUDIO workspaces, watching the preview as you go. The project saves itself as you work.
3. **Go to the SAVE workspace** (**Ctrl+Enter**) and press **Save New Video**. It makes a new file with all your edits; the original is never changed. The orange box beside the workspace tabs shows the file name, the percentage, the speed and the time left. **Abort** stops the run.

**What will be done**, in the SAVE workspace, shows what the next Save New Video makes: the file name, its size, its length, the codec, what happens to the sound, and the changes. It turns amber with a warning if something needs your attention, such as resizing above the source size or sound that can't go into the chosen format.

---

## 🖥️ The preview

| Control | What it does |
|---------|--------------|
| **Original / Result / Split** | **Original** shows the whole frame with the crop box. **Result** shows the finished picture. **Split** shows before on the left and after on the right; drag the divider (or click on the picture) to slide it either way, and double-click to put it back in the middle. The position is remembered. Keys **1 / 2 / 3**. |
| **Crop with the mouse** | On the Original view: drag to draw a crop box, drag inside it to move it, and drag an edge or corner to resize it. Rule-of-thirds lines appear while you drag. |
| **Play / Pause** | Plays the result from the current point, **with sound**, right in the preview (**Space**). Every edit shows as it plays, in whichever view is chosen, and the sound gets the chosen track, the volume and the fades. It plays only the part being kept: from the current point if that's inside it (e.g. after a pause), otherwise from the Start Position, and it stops at the End Position. Pausing leaves you at that point, ready for Set Start / Set End. |
| **Time** | Drag the slider, type a time (e.g. `1:23` or `83.5`) and press Enter, or use **-10s -1s -1f / +1f +1s +10s** (f = one frame). **,** and **.** step one second. |
| **Drag and drop** | Drop a video file onto the preview to open it, just like **Browse** (the preview's outline turns blue while you drag over it). If the open video has unsaved edits you're asked first. Needs the `tkinterdnd2` add-on (built into the Windows .exe; `install.sh` adds it on Linux); without it everything else works. |
| **Trim Video** | The green panel under the time slider, the same width as it: **Set Start Position** and **Set End Position** (**[** and **]**) keep only part of the video. The bar across the top of the panel lines up with the slider and lights up the part being kept; the times show beside the buttons; **Clear** keeps it all. **Save Current Frame as Image** sits to its right. |
| **Save Current Frame as Image** | Saves the finished picture at the current point as a PNG or JPEG. |

The window opens **maximised**. **F11** (or **View > Full Screen**) switches to true full screen, and **Esc** leaves it. **View > Show Log** hides the log to give the tools more room.

---

## 🧰 The tools

| Tab | What's on it |
|-----|--------------|
| **Crop** | Free crop (mouse or exact **Top / Left / Right / Bottom** pixels), a fixed **Shape** (16:9, 4:3, 1:1, 9:16, 4:5, 1.85:1, 2.39:1 or the original's shape) that holds while you drag, **Auto-detect black bars** (FFmpeg's `cropdetect` at three points in the video), and the arrow-key pad (2 px a tap from both sides; the keyboard's arrow keys work too). |
| **Resize** | (The Stretch tab until v3.0.) **Crop Mode** (the frame shrinks to the crop) or **Stretch Mode** (the crop is stretched back to the original frame size, pushing black edges out of the picture). **Stretch**: **Width / Height** from 50% to 250%, and **Stretch to shape** works out the stretch for 4:3, 16:9, 1.85:1, 2.39:1, 1:1 or 9:16. **Resize**: keep size, 2160p (4K), 1440p, 1080p, 720p, 480p, 360p, 50%, 25%, or a **Custom** width × height, with or without **Keep proportions**. Lanczos scaling, in the same pass. |
| **Colour Workspace** | The second tab above the preview (**Ctrl+2**), beside the Video Workspace. The **Scopes** sit in a column on the right of the preview (waveform over RGB Parade; in the Video Workspace too), always in view, and the picture fits the space beside them; the colour sliders are in the right-hand panel, which scrolls on its own. **Sharpness** (Sharpen / Soften, Clarity, Denoise; with **Reset All** for the whole workspace), **Vibrance** (Linear Dodge or Screen), **Auto Levels**, **Warmer / Cooler** (colour temperature, from about 3,500 K to 15,000 K; 0 = 6,500 K daylight) and **Tint** (green ↔ magenta), **Gamma Adjust** (Red / Green / Blue, linked or unlinked), **Black Levels** (each colour's darkest shade moved down or up on its own, with **Auto** to take each to black), **Basics** (Brightness / Contrast / Saturation) and **Shadows**. **Contrast** is a film-style S-curve centred on the video's own average level (measured from a few frames when it opens), with black and white kept in place, so it changes contrast rather than brightness, even on dark films. The **Scopes** are a **luminance waveform** (0 = black to 100 = white, with the darkest and brightest levels and how much is crushed to pure black or clipped to pure white) and an **RGB Parade** (red, green and blue waveforms side by side, with each colour's darkest and brightest levels): level bottoms mean neutral blacks, and one colour sitting higher or lower shows a colour cast. They measure the picture being previewed (Original, or the finished After picture for Result and Split), update as the sliders move, and leave letterbox bars out. The Log isn't shown here: the sliders need the room. |
| **Effects** | **Rotate** 90° right, 180° or 90° left; **Mirror** and **Upside down**; **Deinterlace**; **Fade in** from and **fade out** to black (0.5 to 5 s, and the sound fades too). |
| **Audio** | **Keep** (copied untouched), **Adjust** or **Remove**. **Audio Track**: all tracks, or just one (multi-language files show the multi-language icon). **Adjust** adds FFmpeg Toolkit's **Audio Accessibility** options: **Mode** Off / **Dynamic Normaliser** / **Loudness Compression** (-14, -16, -20, -23 or -27 LUFS), **Compressor** (presets, a curve graph you can drag, Threshold / Ratio / Knee / Attack / Release / Makeup, Auto makeup to the target), **Channels** Original Layout / **Stereo Downmix (Clear Dialogue)** / **Mono** from the Left Channel, the Right Channel or both mixed (a stereo film with one silent side is spotted, warned about over the graph and fixed by **Use the suggestion**), **Output Codec** PCM (Editing) or AAC 256 kb/s (Server Storage), and **Volume** ±20 dB. **Show audio inspector** (a tick box at the top of the tab) floats a window centred over the preview, a little narrower than it, with the **loudness all through the film**: before as a royal blue shape, after (the save) as a bold yellow line (worked out by FFmpeg with the save's own settings, so it is what you will get), the peaks behind in steel blue, red marks where the sound would clip, an amber line at the Loudness Compression target, and for 5.1 sound the **centre (dialogue) channel** in its own lane. Underneath, the loudness before and after in words. Volume and fades show at once; a new Mode, Channels or trim is measured again in about 15-25 s for a 2-hour 5.1 film (Loudness Compression, which can't be split up, takes about 2-3 minutes). Click or drag in it to move the preview there. |
| **Subtitles** | **Show subtitles in the preview** (over the picture as you play). A tick box for each subtitle track (number, language, title, format, forced/default), with **All** / **None** and **Important Subtitle Info**; only the ticked tracks go into the new file. **Add subtitles from a file**: SRT, ASS or WebVTT, with **Add Subtitle File...**, by dropping the file on the preview, or with **Add** beside the files Freddy finds next to the film (or in its `Subs` folder); each goes in as a track you can switch on or off, tagged with its language (guessed from the file name, e.g. `2_English.srt` or `Film.fr.srt`; a menu changes it). **Adjust Timing** beside each ticked text track of the film's own copies it out beside the film (e.g. `Film - track 1 English.srt`) and adds it as a file, with the timing controls and **Find Timing**; the track itself is unticked. A **Formats** box sums up what MKV, MP4 and MOV can hold (MKV turns MP4's own text subtitles into SRT). **Subtitle Band**: a textured band under the picture for the subtitles to sit in (see the 2.2 changelog). **Edit > Reset Subtitles** ticks them all again, takes out any added files and the band. |

Double-click any slider to reset it. Each section has its own **Reset**, and **Edit > Reset All Edits** resets everything. Opening a video always starts it with **no edits**.

### A colour cast in the blacks (Black Levels)

An unusual case, but it explains a problem the other sliders can't fix. Some films have a colour cast in their blacks, often all the way through: in the **RGB Parade** one colour's floor sits above 0 while the others reach it, so every black looks plum, brown, green or blue.

![The RGB Parade before and after Black Levels](screenshots/black_levels_parade.png)

*The Magic Box (1951). Before: red's floor at 10, green's at 0, so the blacks are plum. After Black Levels (Red -7, Green +2, Blue -2): all three down to 0-3.*

Gamma and Warmer / Cooler scale a colour, and 0 stays 0, so they can't move a floor. Auto Levels moves all three together, so the gap stays. **Black Levels** (Colour Workspace, under Gamma Adjust) moves each colour's floor on its own, and **Auto** measures 24 frames spread through the film and takes each colour's darkest shade to black. Set Auto Levels first, then fine-tune by eye.

### Subtitle Band

**Why it's there:** on wide-format films such as CinemaScope (about 2.35:1), the picture is short and wide, so subtitles at its foot can feel intrusive: they sit over faces and action and cover a large share of the picture. The Subtitle Band gives them a place of their own under the picture, so the whole picture stays clear. Tick **Add a Subtitle Band under the picture** on the Subtitles tab; the 2.2 changelog has the details.

### Video Information

**Video Info** (above the preview or next to **Speed**, or **File > Video Information...**, **Ctrl+I**) shows everything ffprobe finds in the video that's open: file size, length, container and overall bitrate; for each video track the codec and profile, picture size and shape, rotation, frame rate (and whether it's variable), scan type, colour format and bit depth, colour range and standard, HDR (HDR10, HLG, Dolby Vision) and bitrate; for each audio track the codec, language, channels and layout, sample rate and bitrate; subtitle tracks (text or picture, language, default/forced); cover pictures and attachments; chapters; and the file's tags (title, creation date, the program that made it). **Copy** and **Save as Text...** keep a copy.

### Video parameters (save and reuse your edits)

- **File > Save Video Parameters...** (**Ctrl+S**) saves every edit plus the export settings to a JSON file named after the video, e.g. `Holiday_parameters.json`, next to the video (you can pick another place).
- **Every save writes it too**: as a save starts, its settings go to `<video name>_parameters.json` next to the video, replacing the one there without asking, so the file always matches the newest save. (Changing settings while a save runs doesn't change that save.)
- **File > Load Video Parameters...** (**Ctrl+L**) applies a saved file to the video that's open, which can be **any** video. Open the video first, then load. Edits that belong to the old video are fitted to the new one: the crop is scaled to its size, and trim points past its end or an audio track it doesn't have are left out. The log lists anything that was changed.

### Projects

Every film opened is a **project**, kept in Freddy's own store (a `Projects` folder beside the app): all the edits, the save settings, copies of any subtitle files added, a thumbnail, and where the film is (the film itself is never copied). A project saves itself a moment after each change. The **Projects** window (at startup, **Ctrl+O**, and after Close Project) lists them newest first, with Name, Folder, Last opened, Length, Picture and Saved, a search box, and **Open**, **New Project**, **Rename**, **Remove** (Freddy forgets the settings; the film isn't touched). A film that has moved shows as *not found*; opening it offers **Locate** or **Replace**. Opening a film that already has a project asks whether to continue it or start fresh.

### Save Workspace (export settings)

The fourth workspace tab, **SAVE** (Ctrl+4; Ctrl+Enter goes there, and again saves): **Where** (Name and Folder, Browse, Open Folder), **How** (the settings below), **What will be done** (one line each: the name, size, length, codec, sound, subtitles and the changes; amber when something needs attention), then **Estimate Time**, **Save New Video** and **Abort**. While a save runs, an orange box beside the workspace tabs shows the file name, the bar, the percentage and the time left, and the other tabs are greyed out.

- **Format:** Same as input (MP4, MOV, MKV and M4V are kept; anything else becomes MKV), **MP4**, **MKV** or **MOV**.
- **Codec:** **H.264** (plays everywhere), **H.265** (smaller files; tagged `hvc1` in MP4/MOV so Apple devices play it), **H.264 (NVIDIA GPU)** / **H.265 (NVIDIA GPU)**, or **Copy original**.
- **NVIDIA GPU** choices appear only when the app finds, at startup, that this PC can encode on an NVIDIA graphics card (FFmpeg's NVENC). They are roughly **3× faster** than the CPU (tested on a GTX 1070 with colour edits: 116 fps against 38–40 fps), but the files are bigger at the same quality, so they're never used unless you choose them. Quality (CRF) sets NVENC's constant quality (`-cq`) and Speed picks its preset (p1–p7). If a saved GPU choice isn't available, What will be done says so and the CPU is used.
- **Copy original** keeps the picture exactly as it is, with no re-encoding. Use it when only the sound changes, e.g. Audio Accessibility on a whole movie: it takes minutes instead of an hour or more, and the picture loses nothing. It works when there are no picture edits (crop, stretch, resize, colour, effects, fades) and no trim; otherwise What will be done turns amber and the picture is encoded as H.264 (on the NVIDIA GPU if there is one). Quality and Speed don't apply to a copied picture.
- **Copy picture if only sound or subs change** (ticked by default): whatever the Codec, when the sound is adjusted or removed and nothing else changes (no picture edits, no trim), the picture is copied as it is, automatically. The line under the export settings says *only the sound changes*. When the only change is to the subtitles (a subtitle file added, or some of the film's own tracks left out) and the sound is kept as it is, the picture **and** the sound are both copied, so the new video takes seconds, or about a minute for a big film (the line says *only the subtitles change*). Untick it to re-encode the picture anyway, e.g. to fix the sound **and** make the file smaller.
- **Quality (CRF):** 14 to 32. Lower means a better picture and a bigger file; 18–23 is typical. A new film starts at **22**, rather than the last film's; a reopened project, or Load Video Parameters, brings back its own.
- **Speed:** ultrafast … veryslow. Slower makes a smaller file at the same quality.

These are remembered between sessions. New videos get a short name: the original name plus **[LF]**, e.g. `Holiday [LF].mkv`, or **[LF+]** when the Subtitle Band is added (`Holiday [LF+].mkv`). What was done is written inside the file instead: in an MKV as the tags `LITTLE_FREDDY_EDITS` (e.g. `cropped, colour, 720p, -20 LUFS, compressed, stereo downmix`) and `ENCODED_BY` (`Little Freddy 2.2`); in an MP4 or MOV as its Comment. Video Info, VLC and MediaInfo show them. Opening a film that already has them (or [LF] in its name) brings a note, since saving it again compresses the picture twice.

### How the preview matches the result

Warmer/Cooler and Tint are applied with FFmpeg's `colorchannelmixer`, using the same colour-temperature formula as FFmpeg's `colortemperature` filter, so the preview matches the finished video exactly. Gamma, Brightness, Contrast and Saturation match to within a couple of levels (Contrast is FFmpeg's `lutyuv` with the same curve as the preview). Sharpening is a close approximation. Denoise works across several frames, so the preview reads half a second of video before each still (and denoises as it plays); it takes a moment to catch up after the slider moves.

### Audio Accessibility

The same options as FFmpeg Toolkit's Audio Accessibility tool, in the same single FFmpeg pass as the picture edits. Optimised for people who are hard of hearing.

- With **Stereo Downmix**, the sound is downmixed *before* it's normalised, so the new file really is at the chosen LUFS target (checked: a 5.1 track set to -20 LUFS measures -20.0 LUFS).
- **PCM in MP4** and **subtitles the format can't hold** are flagged in amber before you run, and you're asked first, as in the Toolkit: *Yes* switches the Format to MKV and keeps the ticked subtitles, *No* leaves out just the tracks the format can't hold, *Cancel* stops.
- Text subtitles become MP4's own format (mov_text) in MP4; MKV copies every kind. Picture subtitles (PGS/VobSub) are placed for the original frame, so after cropping or resizing they may sit a little off.
- Every **Save New Video** writes a report next to the new video, named after it (**`<new video name> - Freddy Report.txt`**, plus a **`.json`** copy for analysis): the input, each change made (every colour setting and effect on its own line), the sound settings, how the save went (time, speed, sizes, bitrates), the estimate against reality, the PC and FFmpeg, the exact command, and the full video parameters. Load Video Parameters can read the `.json`.
- **Help > Audio Accessibility** explains the options.

### Not copied

Data tracks and chapters are not copied to the new file.

---

## 🖥️ Requirements

- **Windows 10/11** or **Linux** (Mint, Ubuntu, Debian and relatives)
- **FFmpeg & FFprobe** (version 4 or newer)
  - Windows: place `ffmpeg.exe` and `ffprobe.exe` in the same folder as the app, or have them on your PATH. **File > Settings** can point to another copy.
  - Linux: installed automatically by `install.sh`
- **Python 3.10+**: only needed to run from source or build the Windows EXE

> Download FFmpeg for Windows from [ffmpeg.org/download.html](https://ffmpeg.org/download.html) (e.g. the gyan.dev "essentials" build).

**FFmpeg is not included** in this repository or its source download (the Windows release zip does include it, see Download and run below). Get it from [ffmpeg.org/download.html](https://ffmpeg.org/download.html) (for example the BtbN or gyan.dev builds). Its licence (LGPL or GPL, depending on the build) is covered under License below.

---

## ⬇️ Download and run (Windows)

1. Download the latest release from the GitHub Releases page and unzip it to any folder. Keep the files together: the EXE needs `ffmpeg.exe` and `ffprobe.exe` beside it.
2. Double-click **`JJ-Little-Freddy.exe`**. No installation is needed. The help is `Little Freddy Help.html` (also **F1**).
3. **Windows may show a SmartScreen warning** the first time, because the app is new and not code-signed. Choose **More info**, then **Run anyway**.

---

## 🚀 Quick Start (Windows)

### Option A — Build the EXE
1. Double-click `build.bat`. If there is more than one `LITTLE FREDDY_v…-W.py` script it lists them (newest first) and you enter the number of the one to build; with one, it builds that.
2. The finished EXE appears in the `dist\` folder (`JJ-Little-Freddy.exe`, and the same EXE under its version-numbered name), with copies of `ffmpeg.exe`, `ffprobe.exe` and the help file (`Little Freddy Help.html`) beside it.
3. Copy those files to any folder you like and double-click the EXE. No installation is needed.
4. At the end, the build **lists package updates** (`check_updates.py`): which of Freddy's packages (PyInstaller, CustomTkinter, Pillow, tkinterdnd2) have newer versions. It only shows them; nothing is installed. A jump in the first number is marked "big change". To update one, run `python -m pip install --upgrade <name>`, test with the script, then build. Tkinter comes with Python itself, so it updates only with a new Python from python.org.

### Option B — Run from source
```bash
pip install customtkinter pillow tkinterdnd2
python "LITTLE FREDDY_v4-1-W.py"
```

---

## 🐧 Quick Start (Linux)

Everything for Linux is in the **`Little Freddy- Linux`** folder.

1. Copy the `Little Freddy- Linux` folder to your home folder (e.g. `~/Little Freddy`).
2. Open a terminal in that folder and run:
   ```bash
   bash install.sh
   ```
   It installs FFmpeg, Python's window toolkit and `paplay` (for Freddy's voice in Help > About; asks for your password), creates a private Python environment with CustomTkinter and Pillow, and adds **Little Freddy Video Editor** to the applications menu and the desktop.
3. Start the app from the applications menu, the desktop icon, or:
   ```bash
   ./run.sh
   ```

Little Freddy installs separately from FFmpeg Toolkit and FFmpeg Core Tools (its own menu entry, desktop icon and log file), so all three can be installed side by side; keep each in its own folder.

**Updating an existing Linux install:** copy the new `LITTLE FREDDY_v…-L.py` into the folder; no reinstall is needed. `run.sh` always starts the highest-numbered version, and the title bar shows which one is running (e.g. **1.0.L**).

See [`Little Freddy- Linux/README.txt`](Little%20Freddy-%20Linux/README.txt) for troubleshooting, uninstalling and building an optional stand-alone Linux program.

---

## ⌨️ Keyboard shortcuts

| Key | Action |
|-----|--------|
| **F1** | Help: the help file, at the part you're working in |
| **F11** / **Esc** | Full screen on / off |
| **Ctrl+1** … **Ctrl+4** | VIDEO / COLOUR / AUDIO / SAVE workspace |
| **Ctrl+O** | Projects (open a film) |
| **Ctrl+W** | Close Project |
| **Ctrl+E** | Estimate Save Time |
| **Ctrl+Enter** | The SAVE workspace; there, Save New Video |
| **Ctrl+I** | Video Information |
| **Ctrl+S** | Save Video Parameters |
| **Ctrl+L** | Load Video Parameters |
| **Ctrl+G** | Go to a time (the time box) |
| **Space** | Play / Pause |
| **Home** | Back to the very start of the video |
| **Arrow keys** | On the Crop tab: crop both sides evenly (→ more off the left and right, ← less; ↑ more off the top and bottom, ↓ less) |
| **1 / 2 / 3** | Original / Result / Split view |
| **,** / **.** | Back / forward one second |
| **[** / **]** | Set Start / Set End |

The Ctrl shortcuts work from any of Freddy's windows (the Audio Inspector and Scopes too) and with Caps Lock on. They're held back only while a dialog is open in front.

(The keys don't act while you're typing in a box. Click the preview first.)

---

## 📁 File Structure

```
LITTLE FREDDY/
├── LITTLE FREDDY_v4-1-W.py         # The app (Windows)
├── build.bat                       # Builds the Windows EXE with PyInstaller
├── check_updates.py                # Lists package updates at the end of a build (installs nothing)
├── generate_ico.py                 # Makes FF-V-app_icon.ico from FF Video Editor.png during the build
├── FF Video Editor.png             # The icon artwork
├── FF-V-app_icon.ico               # Window / EXE icon (also bundled inside the EXE)
├── Ffffreddy.mp4                   # Little Freddy: plays in Help > About (bundled inside the EXE)
├── freddy-finish.mp3               # The short sound when a save finishes (bundled inside the EXE)
├── README.md
├── CHANGELOG.md                    # Every version, newest first
├── LICENSE                         # MIT
├── Little Freddy Help.html         # The help (F1): one file, pictures inside; made by HELP\make_help.py
├── HELP/                           # The help's source: help_source.html, images/, make_help.py, make_help_shots.py
├── docs/                           # The help as a web page (index.html + images/), made by HELP\make_help.py --web
├── RELEASE NOTES - draft.md        # Text for the GitHub release page
├── ARTWORK/                        # The icon artwork (PNG + Photoshop PSD)
├── images/                         # Source artwork for the crop tool's arrow keys
├── screenshots/                    # Images used in this README
└── Little Freddy- Linux/
    ├── LITTLE FREDDY_v4-1-L.py     # The app (Linux)
    ├── install.sh                  # One-time installer
    ├── run.sh                      # Launcher (always runs the newest version)
    ├── lf_app_icon.png             # Menu / desktop icon
    ├── Ffffreddy.mp4               # Little Freddy, for Help > About
    ├── freddy-finish.mp3           # The sound when a save finishes
    ├── README.txt                  # Linux instructions (plain text)
    └── Little Freddy Linux Instructions.docx / .pdf  # Step-by-step Mint guide
```

The Windows and Linux scripts share the same code apart from the Windows-only parts (the drive-activity lights, for example), and carry their own version tag (`4.1.W` / `4.1.L`). Settings are saved in `FFVE-settings.json` next to the app.

---

## 🧱 Built With

- [Python](https://python.org)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter): modern dark-themed UI, in the **JJ Stylish Dashboard** style
- [Pillow](https://python-pillow.org): the live preview
- [FFmpeg & FFprobe](https://ffmpeg.org): the multimedia engine underneath

---

## 📜 License

Little Freddy is released under the **MIT License**: free to use, modify and distribute. See [LICENSE](LICENSE).

**FFmpeg** is a separate program with its own licence. It is not part of Little Freddy's source. If a release includes `ffmpeg.exe` and `ffprobe.exe`, they are an unchanged [BtbN](https://github.com/BtbN/FFmpeg-Builds) Windows build (the release notes name its version). That build is configured with `--enable-gpl --enable-version3`, so **those two files are under the GNU GPL version 3**, not the MIT licence. Their source code is available from [ffmpeg.org](https://ffmpeg.org/download.html) and from BtbN. See [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html).

**Plugin host:** VST3 plugin support runs in a separate helper program, **Freddy Plugin Host**, built with [pedalboard](https://github.com/spotify/pedalboard) (GPLv3). Freddy itself holds no plugin code. If a release includes the helper, its licence is GPLv3.

Windows may show a **SmartScreen** warning the first time you run the EXE, because it is new and not code-signed. Choose **More info**, then **Run anyway**.

---

## 👤 Credits

**Developed by Adrian Newington** — **JELLY-JAZZ SOFTWARE** | **Coding by [Claude.ai](https://claude.ai)**

GitHub: [github.com/SunflowerGUY/JJs-Little-Freddy-Video-Editor](https://github.com/SunflowerGUY/JJs-Little-Freddy-Video-Editor) · Online help: [sunflowerguy.github.io/JJs-Little-Freddy-Video-Editor](https://sunflowerguy.github.io/JJs-Little-Freddy-Video-Editor/)
