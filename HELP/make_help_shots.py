"""
Screenshots for the help file -- Little Freddy Video Editor (5 Nov 2026).

Opens a test copy of the newest script with Saturday Matinee (1954), the made-up test film (from the
Subtitle Toolbox's TEST VIDEO folder; 10 Dec 2026, was a Back to the Future clip), goes through the workspaces and tool tabs, and saves a
picture of each in HELP\\images (JPEG, for a small help file).
No real message boxes or file dialogs are shown, and FFVE-settings.json is left alone.

    python make_help_shots.py
"""
import glob
import importlib.util
import os
import sys
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
IMAGES = os.path.join(HERE, "images")
TEST_SRC = os.path.join(os.path.dirname(APP), "SUBTITLE TOOLBOX", "TEST VIDEO")
# Only the made-up film's files are copied into a folder of their own, so the Subtitles tab's
# "Found beside the film" list shows no real film names (10 Dec 2026).
import shutil as _sh, tempfile as _tf
TEST = os.path.join(_tf.gettempdir(), "little_freddy_help_films")
_sh.rmtree(TEST, ignore_errors=True)
os.makedirs(TEST)
for _n in ("Saturday Matinee (1954).mp4", "Saturday Matinee (1954)-en.srt",
           "Saturday Matinee (1954) - Scope.mp4", "Saturday Matinee (1954) - Scope.srt"):
    _sh.copy(os.path.join(TEST_SRC, _n), TEST)
FILM = os.path.join(TEST, "Saturday Matinee (1954).mp4")   # the made-up test film (10 Dec 2026), not a real one
SUBS = os.path.join(TEST, "Saturday Matinee (1954)-en.srt")
SIZE = (1600, 900)

sys.path.insert(0, APP)
script = sorted(glob.glob(os.path.join(APP, "LITTLE FREDDY_v*-W.py")))[-1]
spec = importlib.util.spec_from_file_location("freddy_for_help", script)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
for name in ("showerror", "showinfo", "showwarning"):
    setattr(m.messagebox, name, lambda *a, **k: None)
for name in ("askyesno", "askyesnocancel", "askokcancel"):
    setattr(m.messagebox, name, lambda *a, **k: True)
m.filedialog.asksaveasfilename = lambda **k: ""
m.filedialog.askopenfilename = lambda **k: ""
m.filedialog.askopenfilenames = lambda **k: ()
m.filedialog.askdirectory = lambda **k: ""
m.FFmpegVideoEditor._maximise = lambda self: None
m.FFmpegVideoEditor._save_settings = lambda self: None   # the real FFVE-settings.json is left alone
# v3.0: the help's projects go in a store of their own, so Adrian's projects are left alone;
# and no Projects window at startup (it's pictured on its own, at the end).
import shutil, tempfile   # noqa: E401,E402
HELP_PROJECTS = os.path.join(tempfile.gettempdir(), "little_freddy_help_projects")
shutil.rmtree(HELP_PROJECTS, ignore_errors=True)
m.FFmpegVideoEditor._projects_dir = lambda self: HELP_PROJECTS
m.FFmpegVideoEditor._startup_checks = lambda self: None
m.FFmpegVideoEditor._warn_if_treated = lambda self, *a: None   # the test clips were made with Freddy: no note in the pictures

from PIL import ImageGrab   # noqa: E402

os.makedirs(IMAGES, exist_ok=True)
m.apply_dashboard_theme()
app = m.FFmpegVideoEditor()
app.geometry(f"{SIZE[0]}x{SIZE[1]}+0+0")


def pump(seconds=0.5):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.02)


def grab(window, name, quality=86):
    window.lift()
    window.attributes("-topmost", True)
    pump(0.4)
    x, y = window.winfo_rootx(), window.winfo_rooty()
    image = ImageGrab.grab((x, y, x + window.winfo_width(), y + window.winfo_height())).convert("RGB")
    image.save(os.path.join(IMAGES, name + ".jpg"), quality=quality, optimize=True)
    window.attributes("-topmost", False)
    print("saved", name, flush=True)


def shot(name):
    pump(1.5)
    grab(app, name)


def grab_part(widget, name, quality=90):
    """A picture of one part of the app (the Scopes), not the whole window."""
    app.lift()
    app.attributes("-topmost", True)
    pump(0.4)
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    image = ImageGrab.grab((x, y, x + widget.winfo_width(), y + widget.winfo_height())).convert("RGB")
    image.save(os.path.join(IMAGES, name + ".jpg"), quality=quality, optimize=True)
    app.attributes("-topmost", False)
    print("saved", name, flush=True)


def dialogs():
    return [w for w in app.winfo_children() if isinstance(w, tk.Toplevel) and w.winfo_viewable()]


def tab(name):
    app._set_workspace(app._WORKSPACES[0])
    app._tabs.set(name)
    app._remember_tab()


def view(name):
    app._compare.set(name)
    app._set_compare(name)


pump(2)
app._open_film(FILM)
pump(6)
app._go_to_time(95.0)
pump(3)
app._show_help()
tab("Crop")
view("Split")
shot("start")      # Freddy with a film open (v3.0: with none, just the plain background)

# Video Workspace: a warmer, brighter look in Split view
tab("Crop")
view("Split")
app._ed["colour"].update({"temp": 30, "r": 10, "g": 10, "b": 10, "saturation": 15})
app._sync_widgets()
app._edit_changed()
shot("video_split")

# Colour Workspace (15 Nov 2026): the same look, the Scopes beside the preview; then the Scopes alone
app._set_workspace(app._WORKSPACES[1])
pump(3)
app._colour_scroll._parent_canvas.yview_moveto(0)  # the sliders from the top
shot("colour")
grab_part(app._scopes["wave"].master.master, "scopes")

# Save Workspace (v3.0)
app._set_workspace(app._WORKSPACES[3])
pump(2)
shot("save")

# The Resize tab (v3.0: Stretch and Resize together)
tab("Resize")
view("Result")
app._ed["resize"] = "720p"
app._sync_widgets()
app._edit_changed()
shot("resize")
app._reset("resize")
tab("Effects")
view("Split")
shot("effects")

# Subtitles: the film's own track and an added file with its timing controls
tab("Subtitles")
if os.path.isfile(SUBS):
    app._add_subtitle_file(SUBS)
pump(1)
# a moment with a line on screen, and the tab scrolled down to the added file's timing
lines = app._parse_srt(open(SUBS, encoding="utf-8").read())[1]
if lines:
    first = lines[min(len(lines) - 1, len(lines) // 3)]
    app._go_to_time((first[0] + first[1]) / 2)
    pump(3)


def descendants(w):
    for c in w.winfo_children():
        yield c
        yield from descendants(c)


for w in descendants(app._tabs.tab("Subtitles")):
    if hasattr(w, "_parent_canvas"):
        pump(0.5)
        w._parent_canvas.yview_moveto(0.30)
shot("subtitles")

# Audio Workspace, with the suggestion used
app._set_workspace(app._WORKSPACES[2])


def measured(limit=120):
    pump(3)
    end = time.time() + limit
    while time.time() < end and (app._insp_run is not None or app._insp_job is not None):
        pump(1)
        print("  measuring...", int(end - time.time()), "s to go", flush=True)
    pump(2)


measured()
print("measured; suggestion:", bool((app._insp or {}).get("suggestion")), flush=True)
if (app._insp or {}).get("suggestion"):
    app._use_suggestion()
    print("suggestion used", flush=True)
measured()
shot("audio")

# Keyboard Shortcuts and About-style dialogs
app._show_shortcuts()
pump(1.5)
for d in dialogs():
    grab(d, "shortcuts")
    d.destroy()

# The Subtitle Band, on a CinemaScope clip made from FAKE MOVIE SCENES\Old West 02.jpg (11 Nov 2026):
#   ffmpeg -loop 1 -framerate 25 -i "Old West 02.jpg" -f lavfi -i anullsrc=r=48000:cl=stereo -t 20
#     -vf "crop=1368:570:4:112,scale=1920:800:flags=lanczos:out_color_matrix=bt709,setsar=1,
#          pad=1920:1080:0:140:black,format=yuv420p" -colorspace bt709 -color_primaries bt709
#     -color_trc bt709 -c:v libx264 -crf 18 -c:a aac "Saturday Matinee (1954) - Scope.mp4"
# with "Saturday Matinee (1954) - Scope.srt" (two made-up lines) beside it in the Toolbox's TEST VIDEO.
app._close_project()
pump(1)
if app._projects_dialog is not None:
    app._projects_dialog.destroy()
    app._projects_dialog = None
app._open_film(os.path.join(TEST, "Saturday Matinee (1954) - Scope.mp4"))
pump(6)
app._add_subtitle_file(os.path.join(TEST, "Saturday Matinee (1954) - Scope.srt"))
pump(1)
tab("Subtitles")
view("Result")
app._ui["band_var"].set(True)
app._toggle_band()
t0 = time.time()
while "detect" in app._busy and time.time() - t0 < 60:
    pump(0.3)
app._go_to_time(5.0)
pump(3)
app._clear_log(app._log_box)
shot("band")

# Crop: the black bars found, on the Original view (the Scope clip has them; Saturday Matinee is full frame)
app._ui["band_var"].set(False)
app._toggle_band()
pump(2)
tab("Crop")
view("Original")
app._auto_detect_bars()
pump(8)
app._ed["crop"].update({"l": 120, "r": 120})
app._sync_widgets()
app._edit_changed()
shot("crop")
app._reset("crop")

# The Projects window (v3.0): the two films opened above, newest first
app._save_project(force=True)
app._show_projects()
pump(2)
grab(app._projects_dialog, "projects")
app._projects_dialog.destroy()
app._projects_dialog = None

for w in app.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
app.destroy()
shutil.rmtree(HELP_PROJECTS, ignore_errors=True)
print("done")
