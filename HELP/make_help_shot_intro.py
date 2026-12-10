"""
The Intro tab's picture for the help file (25 Nov 2026): the same set-up as make_help_shots.py, but only
HELP/images/intro.jpg is made, so the other pictures are left as they are.

Opens a test copy of the newest script with the Back to the Future clip (5.1 sound, from the
Subtitle Toolbox's TEST VIDEO folder), goes through the workspaces and tool tabs, and saves a
picture of each in HELP\\images (JPEG, for a small help file).
No real message boxes or file dialogs are shown, and FFVE-settings.json is left alone.

    python make_help_shot_intro.py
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
TEST = os.path.join(os.path.dirname(APP), "SUBTITLE TOOLBOX", "TEST VIDEO")
FILM = os.path.join(TEST, "A Distant Neighborhood (FRENCH) (6 minutes).mkv")
SUBS = os.path.join(TEST, "Back to the Future (6 mins - ENG - 5.1) Trans.srt")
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



import subprocess   # noqa: E402
STILL = os.path.join(tempfile.gettempdir(), "Opening scene.png")
subprocess.run([os.path.join(APP, "ffmpeg.exe"), "-hide_banner", "-loglevel", "error", "-y", "-ss", "20", "-i", FILM,
                "-frames:v", "1", STILL], check=True)
WORDS = """A Distant Neighborhood (French: Quartier Lointain)

The film follows Thomas Verniaz,
a middle-aged comic artist who,
after visiting his mother's grave
in his hometown,
wakes up 40 years in the past
in the body of his teenage self.

Thomas retains his adult memories
and attempts to use this second chance
to prevent his father Bruno's mysterious
disappearance and spare his mother Anna
the grief that led to her early death."""
pump(2)
app._open_film(FILM)
pump(6)
tab("Intro")
app._ed.update(intro_on=True, intro_text=WORDS, intro_text_name="Intro Text.TXT", intro_bg=True,
               intro_image=STILL)
app._sync_widgets()
app._edit_changed()
view("Split")
shot("intro")
for w in app.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
app.destroy()
print("done")
