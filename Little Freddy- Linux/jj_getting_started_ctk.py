"""Little Freddy's Getting Started window (CustomTkinter): a short picture tour of the four
workspaces, shown on the first run and from Help > Getting Started (2 December 2026).

    import jj_getting_started_ctk as started
    window = started.show_getting_started(app, on_close=None)

A floating window: the NEXT button steps through Welcome, Video, Colour, Audio, Save and a
closing page. Each workspace page has the coloured tab as its heading, the same tabs as the
app, and a drawn picture of what that workspace looks like. Nothing is sent anywhere.
"""

import math
import sys
import tkinter as tk

import customtkinter as ctk

# The app's palette (Little Freddy's dashboard look).
BG, CARD, CARD_2, INSET = "#0b1020", "#151c33", "#1b2442", "#0f1529"
BORDER, TEXT, MUTED, DISABLED = "#2a3458", "#e6e9f5", "#8b93b5", "#566086"
BLUE, GREEN, AMBER, RED = "#3d8bff", "#34d399", "#fbbf24", "#f87171"
TRIM_BRIGHT, TRIM_TEXT, TRIM_CUT = "#4ac600", "#0b2a06", "#ffdd00"

# (word, colour, dim colour, dim text colour): the same four tabs as the workspace bar.
TABS = (("Video", BLUE, "#2d4f86", "#c9d6ee"),
        ("Colour", "#c03fb0", "#6e2f68", "#ead0e6"),
        ("Audio", "#159a7c", "#1d6b58", "#c4e8dc"),
        ("Save", "#f57c00", "#8a4a12", "#f3d8bd"))

WIDTH = 700          # the pictures are drawn on a 700 x ART_H canvas, then scaled
ART_H = 200


def mix(a, b, t):
    a, b = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


class Pen:
    """Draws on a canvas in 'design' units (700 wide), scaled by the screen scaling."""

    def __init__(self, canvas, px):
        self.c, self.px = canvas, px
        self._fonts = {}

    def s(self, v):
        return v * self.px

    def font(self, size, bold=False):
        size = {9: 11, 10: 12}.get(size, size)     # nothing too small to read
        key = (size, bold)
        if key not in self._fonts:
            self._fonts[key] = ctk.CTkFont(size=max(8, round(size * self.px)), weight="bold" if bold else "normal")
        return self._fonts[key]

    def _w(self, width):
        return max(1, round(width * self.px))

    def rect(self, x0, y0, x1, y1, fill="", outline="", width=1, dash=None):
        return self.c.create_rectangle(self.s(x0), self.s(y0), self.s(x1), self.s(y1), fill=fill,
                                       outline=outline, width=self._w(width) if outline else 0, dash=dash)

    def rrect(self, x0, y0, x1, y1, r=8, fill="", outline="", width=1):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
               x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        return self.c.create_polygon([self.s(p) for p in pts], smooth=True, fill=fill, outline=outline,
                                     width=self._w(width) if outline else 0)

    def poly(self, pts, fill="", outline="", width=1):
        return self.c.create_polygon([self.s(p) for p in pts], fill=fill, outline=outline,
                                     width=self._w(width) if outline else 0)

    def line(self, pts, fill=TEXT, width=1, dash=None, arrow=None):
        return self.c.create_line([self.s(p) for p in pts], fill=fill, width=self._w(width), dash=dash,
                                  arrow=arrow, capstyle="round", joinstyle="round")

    def oval(self, x0, y0, x1, y1, fill="", outline="", width=1):
        return self.c.create_oval(self.s(x0), self.s(y0), self.s(x1), self.s(y1), fill=fill, outline=outline,
                                  width=self._w(width) if outline else 0)

    def text(self, x, y, text, size=11, bold=False, fill=TEXT, anchor="w"):
        return self.c.create_text(self.s(x), self.s(y), text=text, font=self.font(size, bold), fill=fill,
                                  anchor=anchor)

    def measure(self, text, size=11, bold=False):
        return self.font(size, bold).measure(text) / self.px

    def pill(self, x, y, text, fill, ink="#ffffff", size=10, bold=True, pad=8, h=18):
        """A small rounded label; returns the x where it ends."""
        w = self.measure(text, size, bold) + 2 * pad
        self.rrect(x, y, x + w, y + h, r=h / 2, fill=fill)
        self.text(x + w / 2, y + h / 2 + 0.5, text, size, bold, ink, "center")
        return x + w


# ---------------------------------------------------------------- the tab headings

WINDOWS = {"Projects": (BLUE, "File > Projects  (Ctrl+O)"),
           "Batch Save": ("#f57c00", "File > Batch Save, or the button in Projects")}


def draw_window_heading(pen, name, width=WIDTH):
    """Projects and Batch Save are windows of their own, not workspaces, so they get a window's
    title bar for a heading instead of the workspace tabs."""
    colour, where = WINDOWS[name]
    h, strip = 40, 5
    pen.rrect(8, 4, width - 8, h + 8, r=10, fill="#0b5aa8")
    pen.rect(8, 24, width - 8, h, fill="#0b5aa8")
    pen.rrect(20, 14, 38, 32, r=5, fill="#3d8bff")
    pen.text(29, 23.5, "F", 11, True, "#ffffff", "center")
    pen.text(48, 23.5, name, 16, True, "#ffffff")
    pen.text(width - 22, 23.5, where, 11, False, "#cfe3ff", "e")
    pen.rect(0, h, width, h + strip, fill=colour)


def draw_heading(pen, active, width=WIDTH):
    """The workspace tabs as the app draws them. active: 0..3 puts that tab in front, the
    others dim; None shows all four bright over a strip of all four colours; "" draws nothing
    (the FFmpeg page: the tabs aren't what it is about, Adrian 3 Dec 2026)."""
    if active == "":
        return []
    if isinstance(active, str):
        return draw_window_heading(pen, active, width)
    h, strip = 40, 5
    r, x = 10, 8
    spans = []
    for i, (word, colour, dim, dim_text) in enumerate(TABS):
        front = active is None or i == active
        label = word.upper()
        w = pen.measure(label, 16 if front else 14, True) + (46 if front else 36)
        top = 0 if front else 8
        fill = colour if front else dim
        pen.c.create_arc(pen.s(x), pen.s(top), pen.s(x + 2 * r), pen.s(top + 2 * r), start=90, extent=90,
                         fill=fill, outline=fill)
        pen.c.create_arc(pen.s(x + w - 2 * r), pen.s(top), pen.s(x + w), pen.s(top + 2 * r), start=0,
                         extent=90, fill=fill, outline=fill)
        pen.rect(x + r, top, x + w - r, top + r, fill=fill)
        pen.rect(x, top + r, x + w, h, fill=fill)
        pen.text(x + w / 2, (top + h) / 2 + 1, label, 16 if front else 14, True,
                 "#ffffff" if front else dim_text, "center")
        spans.append((x, x + w))
        x += w + 4
    if active is None:
        quarter = width / 4
        for i, (_w, colour, _d, _t) in enumerate(TABS):
            pen.rect(i * quarter, h, (i + 1) * quarter + 1, h + strip, fill=colour)
    else:
        pen.rect(0, h, width, h + strip, fill=TABS[active][1])
    return spans


# ---------------------------------------------------------------- the pictures

def card(p, x0, y0, x1, y1, fill=CARD_2, r=8):
    p.rrect(x0, y0, x1, y1, r=r, fill=fill, outline=BORDER)


def scene(p, x0, y0, x1, y1, vivid=True):
    """A little landscape standing in for a film frame."""
    w, h = x1 - x0, y1 - y0
    sky, sun, far, near, grass = (("#4f86d6", "#ffd45c", "#3a4f7a", "#27375a", "#3c8a4c") if vivid else
                                  ("#5c6f8a", "#a8a08a", "#4a5568", "#3c4658", "#5a6a5c"))
    p.rect(x0, y0, x1, y0 + h * 0.62, fill=sky)
    p.rect(x0, y0 + h * 0.62, x1, y1, fill=grass)
    p.oval(x0 + w * 0.68, y0 + h * 0.12, x0 + w * 0.68 + h * 0.26, y0 + h * 0.12 + h * 0.26, fill=sun)
    p.poly([x0, y0 + h * 0.62, x0 + w * 0.22, y0 + h * 0.28, x0 + w * 0.46, y0 + h * 0.62], fill=far)
    p.poly([x0 + w * 0.3, y0 + h * 0.62, x0 + w * 0.58, y0 + h * 0.22, x0 + w * 0.9, y0 + h * 0.62], fill=near)
    p.poly([x0 + w * 0.7, y0 + h * 0.62, x0 + w * 0.88, y0 + h * 0.4, x1, y0 + h * 0.62], fill=far)


def hazard_bar(p, x0, y0, x1, y1, keep0, keep1):
    """The trim bar: yellow and black stripes for what is cut, green for what is kept."""
    p.rect(x0, y0, x1, y1, fill=TRIM_CUT)
    h = y1 - y0
    for side in ((x0, keep0), (keep1, x1)):
        s = side[0]
        while s < side[1]:
            a, b = s, min(s + h, side[1])
            p.poly([a, y1, a + 5, y1, min(a + 5 + h, side[1]), y0, min(a + h, side[1]), y0], fill="#000000")
            s += 10
    p.rect(keep0, y0, keep1, y1, fill=TRIM_BRIGHT)
    p.text((keep0 + keep1) / 2, (y0 + y1) / 2 + 0.5, "kept", 10, True, TRIM_TEXT, "center")


def art_welcome(p):
    """Your film -> the four workspaces -> the new video."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    y0, y1 = 44, 156
    # the film going in and the new video coming out
    for x, label, tint in ((20, "Your film", "#3a4f7a"), (574, "New video", "#f57c00")):
        card(p, x, 62, x + 106, 138, fill=INSET)
        p.rect(x + 8, 70, x + 98, 118, fill=tint)
        scene(p, x + 8, 70, x + 98, 118, vivid=x > 100)
        p.text(x + 53, 128, label, 11, True, TEXT, "center")
    # the four workspaces between
    x = 150
    sizes = (("Video", "crop, trim,\nresize"), ("Colour", "colour and\nsharpness"),
             ("Audio", "clear\nsound"), ("Save", "make the\nnew video"))
    for i, (word, hint) in enumerate(sizes):
        colour = TABS[i][1]
        p.rrect(x, y0, x + 92, y1, r=10, fill=mix(CARD_2, colour, 0.12), outline=colour, width=2)
        p.rrect(x, y0, x + 92, y0 + 26, r=10, fill=colour)
        p.rect(x, y0 + 14, x + 92, y0 + 26, fill=colour)
        p.text(x + 46, y0 + 14, word.upper(), 12, True, "#ffffff", "center")
        p.text(x + 46, y0 + 62, hint, 10, False, TEXT, "center")
        p.text(x + 46, y1 - 14, str(i + 1), 13, True, colour, "center")
        if i < 3:
            p.line((x + 94, 100, x + 102, 100), fill=MUTED, width=2, arrow="last")
        x += 102
    p.line((130, 100, 148, 100), fill=MUTED, width=2, arrow="last")
    p.line((560, 100, 572, 100), fill=MUTED, width=2, arrow="last")


def art_ffmpeg(p):
    """Freddy's top row with the two lights, the folder they live in, and what the colours mean."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    # the top row of Freddy's window: menus on the left, the two lights on the right
    p.rrect(18, 12, 682, 52, r=8, fill=BG, outline=BORDER)
    x = 30
    for name in ("File", "Edit", "View", "Play", "Tools", "Help"):
        p.text(x, 32.5, name, 12, False, TEXT)
        x += p.measure(name, 12) + 22
    right = 672
    for text in ("ffprobe found", "ffmpeg found"):
        w = p.measure(text, 11, True) + 34
        p.rrect(right - w, 20, right, 45, r=12, fill=CARD, outline=BORDER)
        p.oval(right - w + 10, 27.5, right - w + 20, 37.5, fill=GREEN)
        p.text(right - w + 26, 33, text, 11, True, MUTED)
        right -= w + 8
    p.rrect(right - 2, 15, 677, 50, r=14, outline=AMBER, width=2)
    p.line((right + 70, 52, right + 70, 70), fill=AMBER, width=2, arrow="first")
    p.text(right + 78, 66, "the two lights, top right", 10, True, AMBER)
    # the folder: both programs sit beside Freddy
    exe = ".exe" if sys.platform == "win32" else ""
    card(p, 18, 84, 330, 186, fill=INSET)
    p.text(30, 98, "Freddy's folder", 11, True, MUTED)
    for i, (name, tint) in enumerate((("JJ-Little-Freddy" + exe, BLUE), ("ffmpeg" + exe, GREEN),
                                      ("ffprobe" + exe, GREEN))):
        y = 116 + i * 24
        p.rrect(32, y - 8, 46, y + 8, r=3, fill=tint)
        p.text(56, y + 0.5, name, 11, i > 0, TEXT)
    # what the colours mean
    card(p, 346, 84, 682, 186, fill=INSET)
    p.text(358, 98, "What the lights say", 11, True, MUTED)
    for i, (colour, words) in enumerate(((GREEN, "Green: found and ready"),
                                         (RED, "Flashing red: FFmpeg is missing"),
                                         (AMBER, "Amber: FFprobe is missing"))):
        y = 116 + i * 24
        p.oval(360, y - 6, 372, y + 6, fill=colour)
        p.text(382, y + 0.5, words, 11, False, TEXT)


def art_video(p):
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    # the preview: a film with black bars, and the crop box
    p.rect(18, 14, 430, 152, fill="#000000")
    scene(p, 18, 34, 430, 132)
    p.rect(60, 34, 388, 132, outline="#ffffff", width=2, dash=(5, 3))
    for cx, cy in ((60, 34), (388, 34), (60, 132), (388, 132)):
        p.rect(cx - 4, cy - 4, cx + 4, cy + 4, fill="#ffffff")
    p.text(24, 24, "black bars", 10, False, MUTED)
    p.text(24, 142, "black bars", 10, False, MUTED)
    p.pill(286, 18, "Original   Result   Split", "#2a3458", MUTED, 9, False, 6, 14)
    # the trim bar
    hazard_bar(p, 18, 162, 430, 180, 84, 372)
    # the tools on the right
    card(p, 446, 14, 686, 186, fill=INSET)
    x = 454
    for i, name in enumerate(("Crop", "Resize", "Effects", "Subtitles", "Intro")):
        w = p.measure(name, 10, True) + 9
        p.rrect(x, 22, x + w, 40, r=6, fill=BLUE if i == 0 else CARD_2)
        p.text(x + w / 2, 31.5, name, 10, True, "#ffffff" if i == 0 else MUTED, "center")
        x += w + 2
    p.text(456, 58, "Edges (pixels)", 10, False, MUTED)
    for i, name in enumerate(("Left", "Right", "Top", "Bottom")):
        bx = 456 + i * 56
        p.rrect(bx, 68, bx + 50, 86, r=5, fill=CARD_2, outline=BORDER)
        p.text(bx + 25, 77.5, name, 9, False, MUTED, "center")
    p.text(456, 104, "Shape", 10, False, MUTED)
    p.rrect(500, 96, 632, 114, r=5, fill=CARD_2, outline=BORDER)
    p.text(508, 105.5, "Free  /  16:9  /  4:3", 9, False, TEXT)
    p.pill(456, 126, "Auto-detect black bars", BLUE, size=10, pad=10, h=22)
    p.text(456, 164, "Resize to 720p, 1080p...", 10, False, MUTED)


def art_colour(p):
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    # before and after, side by side
    for i, (x0, vivid, tag) in enumerate(((18, False, "BEFORE"), (176, True, "AFTER"))):
        scene(p, x0, 14, x0 + 152, 152, vivid)
        p.pill(x0 + 6, 20, tag, "#00000099" if False else "#101830", "#ffffff" if vivid else MUTED, 9, True, 6, 14)
    p.line((172, 14, 172, 152), fill="#ffffff", width=2)
    p.line((18, 168, 330, 168), fill=BORDER, width=4)
    p.oval(168, 162, 180, 174, fill="#ffffff")
    # the scopes
    card(p, 340, 14, 448, 82, fill=INSET)
    p.text(346, 22, "Waveform", 9, False, MUTED)
    for k in range(3):
        p.line((346, 72 - k * 14, 442, 72 - k * 14), fill="#1c2748", width=1)
    pts = []
    for i in range(48):
        x = 346 + i * 2
        pts += [x, 66 - 22 * (0.5 + 0.5 * math.sin(i / 5.0)) - 8 * (0.5 + 0.5 * math.sin(i / 1.7))]
    p.line(pts, fill=GREEN, width=2)
    card(p, 340, 88, 448, 152, fill=INSET)
    p.text(346, 96, "RGB Parade", 9, False, MUTED)
    for j, colour in enumerate(("#ef4444", "#34d399", "#3d8bff")):
        for i in range(14):
            x = 348 + j * 33 + i * 2
            top = 146 - 30 * (0.45 + 0.5 * abs(math.sin(i / 2.2 + j)))
            p.rect(x, top, x + 1.6, 146, fill=colour)
    # the sliders
    card(p, 460, 14, 686, 186, fill=INSET)
    rows = (("Vibrance", "#6b7599", "#ff4fd8"), ("Warmer / Cooler", "#3d8bff", "#ff9a3d"),
            ("Contrast", "#2b3350", "#e6e9f5"), ("Saturation", "#6b7599", "#ef4444"),
            ("Shadows", "#151c33", "#9aa6cf"), ("Sharpness", "#6b7599", "#3d8bff"))
    for i, (name, a, b) in enumerate(rows):
        y = 22 + i * 26
        p.text(470, y + 6, name, 10, False, TEXT)
        for k in range(24):
            p.rect(570 + k * 4.6, y + 1, 570 + (k + 1) * 4.6 + 0.5, y + 11, fill=mix(a, b, k / 23))
        p.oval(570 + (0.35 + 0.1 * (i % 3)) * 110 - 6, y - 1, 570 + (0.35 + 0.1 * (i % 3)) * 110 + 6, y + 13,
               fill="#ffffff", outline="#0b1020")
    p.text(24, 186, "Scopes beside the picture show what the colours are doing", 10, False, MUTED)


def art_audio(p):
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    # the Audio Inspector: loudness through the film
    card(p, 18, 14, 682, 100, fill=INSET)
    base, tall = 94, 66
    before = []
    after = []
    for i in range(0, 321):
        x = 26 + i * 2.0
        spike = 0.55 * math.exp(-((i - 92) / 5) ** 2) + 0.6 * math.exp(-((i - 232) / 6) ** 2)
        level = 0.16 + 0.12 * abs(math.sin(i / 9.0)) + 0.1 * abs(math.sin(i / 3.3)) + spike
        if 130 < i < 190:
            level *= 0.45                     # a quiet scene: whispered dialogue
        before.append((x, base - tall * min(level, 0.98)))
        flat = 0.36 + 0.04 * math.sin(i / 7.0)
        after.append((x, base - tall * flat))
    p.poly([26, base] + [v for pt in before for v in pt] + [26 + 640, base], fill="#4169e1")
    p.line([v for pt in after for v in pt], fill=AMBER, width=2)
    for i in (92, 232):
        p.rect(26 + i * 2 - 4, 22, 26 + i * 2 + 4, 27, fill=RED)
    lx = 500
    p.rect(lx, 20, lx + 10, 30, fill="#4169e1")
    p.text(lx + 14, 25.5, "now", 9, False, TEXT)
    p.line((lx + 48, 25, lx + 62, 25), fill=AMBER, width=2)
    p.text(lx + 66, 25.5, "after", 9, False, TEXT)
    p.rect(lx + 104, 20, lx + 114, 30, fill=RED)
    p.text(lx + 118, 25.5, "too loud", 9, False, TEXT)
    p.text(30, 24, "Audio Inspector", 10, True, MUTED)
    # the compressor curve
    card(p, 18, 108, 190, 186, fill=INSET)
    p.text(26, 118, "Compressor", 10, True, MUTED)
    p.line((30, 176, 178, 128), fill="#2a3458", width=1, dash=(3, 3))
    p.line((30, 176, 100, 144, 178, 128), fill=GREEN, width=3)
    # the VU meter
    card(p, 198, 108, 450, 186, fill=INSET)
    p.text(206, 118, "VU meter", 10, True, MUTED)
    for i in range(26):
        lit = i < 17
        colour = GREEN if i < 18 else (AMBER if i < 23 else RED)
        p.rect(208 + i * 9, 134, 215 + i * 9, 160, fill=colour if lit else mix(colour, INSET, 0.78))
    p.text(208, 174, "quiet", 9, False, MUTED)
    p.text(442, 174, "loud", 9, False, MUTED, "e")
    # the settings
    card(p, 458, 108, 682, 186, fill=INSET)
    for i, (name, value) in enumerate((("Sound", "Adjust"), ("Loudness Compression", "-20 LUFS"),
                                       ("Stereo Downmix", "Clear Dialogue"))):
        y = 116 + i * 24
        p.text(466, y + 9, name, 9, False, TEXT)
        w = p.measure(value, 9, True) + 16
        p.rrect(674 - w, y, 674, y + 18, r=6, fill="#159a7c")
        p.text(674 - w / 2, y + 9.5, value, 9, True, "#ffffff", "center")


def art_save(p):
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    orange = TABS[3][1]
    # your film is kept; a new video is made
    card(p, 22, 30, 150, 112, fill=INSET)
    scene(p, 30, 38, 142, 90, vivid=False)
    p.text(86, 101, "Your film", 11, True, TEXT, "center")
    p.text(86, 124, "never changed", 10, False, MUTED, "center")
    p.line((158, 71, 262, 71), fill=orange, width=3, arrow="last")
    p.text(210, 58, "Freddy fixes it", 10, False, MUTED, "center")
    card(p, 270, 30, 398, 112, fill=INSET)
    p.rect(270, 30, 398, 112, outline=orange, width=2)
    scene(p, 278, 38, 390, 90, vivid=True)
    p.text(334, 101, "New video", 11, True, TEXT, "center")
    # saving
    p.rrect(22, 146, 398, 162, r=8, fill=INSET, outline=BORDER)
    p.rrect(24, 148, 262, 160, r=6, fill=orange)
    p.text(210, 154.5, "Saving...", 9, True, "#ffffff", "center")
    p.text(22, 178, "Estimate Time tells you how long it will take first", 10, False, MUTED)
    # the Save workspace's controls
    card(p, 424, 14, 686, 186, fill=INSET)
    p.text(436, 26, "Where", 11, True, orange)
    p.rrect(436, 36, 568, 54, r=5, fill=CARD_2, outline=BORDER)
    p.text(444, 45.5, "Name of the new video", 9, False, MUTED)
    p.rrect(574, 36, 676, 54, r=5, fill=CARD_2, outline=BORDER)
    p.text(582, 45.5, "Folder", 9, False, MUTED)
    p.text(436, 72, "How", 11, True, orange)
    x = 436
    for name in ("Format", "Codec", "Quality"):
        w = p.measure(name, 9, True) + 18
        p.rrect(x, 82, x + w, 100, r=6, fill=CARD_2, outline=BORDER)
        p.text(x + w / 2, 91.5, name, 9, True, TEXT, "center")
        x += w + 6
    p.text(436, 118, "What will be done", 11, True, orange)
    for i, line in enumerate(("Resize to 720p", "Loudness -20 LUFS")):
        p.oval(438, 133 + i * 14, 443, 138 + i * 14, fill=GREEN)
        p.text(450, 135.5 + i * 14, line, 9, False, TEXT)
    p.rrect(436, 160, 676, 180, r=8, fill=orange)
    p.text(556, 170.5, "SAVE NEW VIDEO", 11, True, "#ffffff", "center")


def art_projects(p):
    """The Projects window: one row for every film opened."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    p.text(26, 24, "Projects", 13, True, TEXT)
    p.text(104, 24, "Every film you open is a project: Freddy keeps its settings, so you can carry on later.",
           13, False, GREEN)
    p.rrect(18, 40, 682, 60, r=6, fill=CARD_2)
    cols = ((76, "Name"), (300, "Folder"), (430, "Last opened"), (540, "Length"), (620, "Saved"))
    for x, name in cols:
        p.text(x, 50.5, name, 10, True, TEXT)
    rows = (("Honey.mkv", "M:/Films", "Today", "1:42:10", "Yes", False),
            ("The Magic Box.mkv", "M:/Films", "Yesterday", "1:36:05", "No", True),
            ("Gilda.mkv", "M:/Films", "2 Dec", "1:50:30", "No", False))
    for i, (name, folder, when, length, saved, sel) in enumerate(rows):
        y = 66 + i * 30
        p.rrect(18, y, 682, y + 28, r=6, fill="#223b6c" if sel else INSET)
        scene(p, 26, y + 4, 62, y + 24, vivid=bool(i % 2 == 0))
        p.text(76, y + 14.5, name, 11, True, TEXT)
        p.text(300, y + 14.5, folder, 10, False, MUTED)
        p.text(430, y + 14.5, when, 10, False, MUTED)
        p.text(540, y + 14.5, length, 10, False, MUTED)
        p.text(620, y + 14.5, saved, 10, True, GREEN if saved == "Yes" else MUTED)
    y = 166
    p.rrect(18, y, 118, y + 24, r=8, fill="#b4234a")
    p.text(68, y + 12.5, "EXIT FREDDY", 10, True, "#ffffff", "center")
    for x, name in ((130, "Remove"), (196, "Rename")):
        p.rrect(x, y, x + 58, y + 24, r=8, fill=CARD_2)
        p.text(x + 29, y + 12.5, name, 10, False, DISABLED, "center")
    p.rrect(400, y, 500, y + 24, r=8, fill="#f57c00")
    p.text(450, y + 12.5, "Batch Save", 11, True, "#ffffff", "center")
    p.rrect(510, y, 600, y + 24, r=8, fill=CARD_2, outline=BORDER)
    p.text(555, y + 12.5, "New Project", 10, True, TEXT, "center")
    p.rrect(610, y, 682, y + 24, r=8, fill=BLUE)
    p.text(646, y + 12.5, "Open", 11, True, "#ffffff", "center")


def art_batch(p):
    """Batch Save: tick the films and save them all, one after another."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    orange, muted = TABS[3][1], "#745538"
    rows = (("Honey.mkv", "Saved", 1.0, GREEN), ("The Magic Box.mkv", "Saving 55%", 0.55, orange),
            ("Gilda.mkv", "Waiting", 0.0, muted), ("Casablanca.mkv", "Waiting", 0.0, muted))
    for i, (name, status, frac, colour) in enumerate(rows):
        y = 14 + i * 44
        card(p, 18, y, 450, y + 38, fill=INSET)
        p.rrect(28, y + 11, 44, y + 27, r=4, fill=BLUE)
        p.line((31, y + 19, 35, y + 23, 41, y + 15), fill="#ffffff", width=2)
        p.text(54, y + 12, name, 11, True, TEXT)
        p.text(440, y + 12, status, 10, True, GREEN if frac == 1 else MUTED, "e")
        p.rrect(54, y + 22, 440, y + 32, r=5, fill=CARD, outline=colour, width=1.5)
        if frac:
            p.rrect(55, y + 23, 55 + 384 * frac, y + 31, r=4, fill=colour)
    card(p, 466, 14, 682, 186, fill=INSET)
    p.text(478, 30, "Tick the films to save", 11, True, TEXT)
    p.text(478, 50, "Each one uses the adjustments", 10, False, MUTED)
    p.text(478, 64, "you set in its own project.", 10, False, MUTED)
    p.rrect(478, 90, 670, 124, r=10, fill=TABS[3][1])
    p.text(574, 107.5, "SAVE ALL", 14, True, "#ffffff", "center")
    p.rrect(478, 136, 570, 160, r=8, fill="#b4234a")
    p.text(524, 148.5, "Abort", 11, True, "#ffffff", "center")
    p.text(478, 176, "Runs on its own, one film after another", 9, False, MUTED)



def art_batch_plan(p):
    """Set each film up now; save them all later."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    films = (("Honey.mkv", (0, 1, 2)), ("The Magic Box.mkv", (0, 2)), ("Gilda.mkv", (1,)))
    for i, (name, tabs) in enumerate(films):
        y = 14 + i * 50
        card(p, 18, y, 470, y + 44, fill=INSET)
        scene(p, 26, y + 6, 66, y + 38, vivid=False)
        p.text(76, y + 13, name, 12, True, TEXT)
        x = 76
        for k in tabs:
            x = p.pill(x, y + 23, TABS[k][0], TABS[k][1], size=10, pad=7, h=17) + 5
        p.text(462, y + 22, "Saved: No", 11, True, MUTED, "e")
    p.text(18, 176, "Nothing is saved yet: only the adjustments are remembered.", 11, False, MUTED)
    p.line((482, 83, 520, 83), fill=MUTED, width=2, arrow="last")
    card(p, 530, 14, 682, 150, fill=INSET)
    p.oval(580, 30, 628, 78, fill="#f5d27a")             # a moon: later tonight
    p.oval(594, 24, 640, 70, fill=INSET)
    p.text(606, 100, "Later", 14, True, "#f57c00", "center")
    p.text(606, 112, "one click saves", 11, False, TEXT, "center")
    p.text(606, 128, "them all", 11, False, TEXT, "center")
    p.rrect(540, 158, 672, 182, r=8, fill="#f57c00")
    p.text(606, 170.5, "Batch Save", 12, True, "#ffffff", "center")


def art_batch_notes(p):
    """What Batch Save checks before it saves a film."""
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    rows = (("Gilda.mkv", "Ready", GREEN, ""),
            ("Casablanca.mkv", "Needs a choice", AMBER, "Subtitles this format cannot hold"),
            ("Honey.mkv", "Not prepared", BLUE, "Prepare opens it once, then it can be batched"))
    for i, (name, status, colour, reason) in enumerate(rows):
        y = 14 + i * 54
        card(p, 18, y, 410, y + 48, fill=INSET)
        p.text(30, y + 14, name, 12, True, TEXT)
        p.text(398, y + 14, status, 11, True, colour, "e")
        if reason:
            p.text(30, y + 33, reason, 10, False, MUTED)
    p.text(18, 186, "A report is written beside each new video.", 11, False, MUTED)
    card(p, 430, 14, 682, 176, fill=INSET)
    p.text(442, 32, "The new file already exists", 12, True, TEXT)
    p.text(442, 52, "What should Freddy do?", 11, False, MUTED)
    for j, (name, fill) in enumerate((("Replace", "#b4234a"), ("Keep both", BLUE), ("Skip", CARD_2))):
        y = 72 + j * 32
        p.rrect(442, y, 670, y + 26, r=8, fill=fill, outline=BORDER if fill == CARD_2 else "")
        p.text(556, y + 13.5, name, 12, True, "#ffffff", "center")


def art_ready(p):
    card(p, 2, 2, WIDTH - 2, ART_H - 2, fill=CARD, r=12)
    for x0, menu, items, hot in ((60, "File", ("Settings...", "Close Project"), "Projects...      Ctrl+O"),
                                 (390, "Help", ("Keyboard Shortcuts", "About"), "Getting Started")):
        p.rrect(x0, 20, x0 + 54, 44, r=6, fill=CARD_2, outline=BORDER)
        p.text(x0 + 27, 32.5, menu, 12, True, TEXT, "center")
        p.rrect(x0, 50, x0 + 250, 178, r=8, fill=INSET, outline=BORDER)
        p.rrect(x0 + 8, 58, x0 + 242, 90, r=6, fill=BLUE)
        p.text(x0 + 20, 74.5, hot, 13, True, "#ffffff")
        for i, item in enumerate(items):
            p.text(x0 + 20, 108 + i * 28, item, 12, False, MUTED)
    p.text(60, 190, "Open a film from here", 10, False, MUTED)
    p.text(390, 190, "Come back to this tour any time", 10, False, MUTED)


# ---------------------------------------------------------------- the pages

# (heading tab or None, title, opening line, [(term, text)], picture)
PAGES = (
    (None, "Welcome to Little Freddy",
     "Little Freddy fixes movies: a better picture, clearer sound and subtitles that work. "
     "It has four workspaces, one tab each across the top. Work along them from left to right.",
     (("Video", "Crop, resize and trim the picture, and choose the subtitles."),
      ("Colour", "Fix the colour, brightness, sharpness, gamma and black levels."),
      ("Audio", "Make quiet voices clear and loud bangs gentler. (Helps those who are Hard of Hearing)."),
      ("Save", "Choose Filename, Location, Encoding settings.")), art_welcome),
    ("", "FFmpeg and FFprobe: the engine",
     "Freddy needs two free programs, FFmpeg and FFprobe, to read your films and make the new videos.",
     (("FFmpeg", "Does the real work: it plays your film and makes the new video. Freddy cannot save without it."),
      ("FFprobe", "Reads a film's details, such as its length, sound tracks and subtitles. It comes with FFmpeg."),
      ("Where", "Keep both in Freddy's own folder, or choose FFmpeg in File > Settings. Version 4 or newer."),
      ("The two lights", "Top right of the window. Green means found and ready. "
                         "Flashing red or amber means one is missing.")), art_ffmpeg),
    ("Projects", "Projects: your list of films",
     "Every film you open becomes a project, kept in a list. This is where you begin.",
     (("New Project", "Choose a film, or drop one on the window, to start working on it."),
      ("Open", "Pick a project from the list to carry on where you left off."),
      ("Remembered", "Your adjustments are stored with each project, so close it and return any day."),
      ("Saved column", "Shows which films you have already made a new video from.")), art_projects),
    (0, "Video: shape the picture",
     "The big preview is on the left and the tools are on the right.",
     (("Preview", "Switch between Original, Result and Split to compare before and after."),
      ("Crop and Resize", "Cut away black bars, then shrink the film to 720p or another size."),
      ("Trim", "Set a Start and an End Position to keep just the part you want."),
      ("Other tabs", "Subtitles: tick the ones to keep, or add your own file. "
                     "Effects: rotate and fade. Intro: scrolling text.")), art_video),
    (1, "Colour: bring the picture to life",
     "The same preview, with the Scopes beside it and the colour sliders on the right.",
     (("Scopes", "A brightness graph and a red, green and blue Parade show what the colours are doing."),
      ("Quick fixes", "Auto Levels, Vibrance and Warmer / Cooler give a good start in one click."),
      ("Fine tuning", "Gamma, Contrast, Saturation, Shadows and Black Levels, for dark or dull films."),
      ("Sharpness", "Sharpen, soften or remove grain with Denoise.")), art_colour),
    (2, "Audio: hear every word",
     "Across the top, the Audio Inspector draws how loud the film is, all the way through.",
     (("Inspector", "Blue is the sound now, the yellow line is after your changes, and red marks clipping."),
      ("Loudness Compression", "Made to help the hard of hearing: it reduces the dynamic range, lifting quiet speech and calming loud bangs."),
      ("Clear Dialogue", "Stereo Downmix folds surround sound down with the voices up front."),
      ("Your choice", "Keep the sound as it is, remove it, or adjust one track or all of them.")), art_audio),
    (3, "Save: make the new video",
     "Your original film is never changed. Freddy makes a new video.",
     (("Where", "Name the new video and choose its folder."),
      ("How", "Choose the Format, Codec and Quality. The starting choices suit most films."),
      ("What will be done", "A plain list of every change, to check before you save."),
      ("Save New Video", "Press the orange button. Abort stops it at any time.")), art_save),
    ("Batch Save", "Batch Save: set up now, save later",
     "You do not have to save each film straight away. Adjust them now, and save them all when it suits you.",
     (("Adjust", "Open a film and make its changes in Video, Colour and Audio, as you normally would."),
      ("Leave it", "Close the project without saving. Every adjustment is remembered in the Projects list."),
      ("Repeat", "Do the same for as many films as you like. Each one keeps its own adjustments."),
      ("Save later", "Run Batch Save when it is convenient, such as at the end of the day.")), art_batch_plan),
    ("Batch Save", "Batch Save: run them all",
     "Batch Save makes every new video in one run, without opening the films.",
     (("Open it", "Press Batch Save in the Projects window, or use File > Batch Save."),
      ("Tick", "Tick the films you want. Waiting films are muted orange, and the one being saved is bright."),
      ("SAVE ALL", "Freddy saves them one after another. Walk away, or leave it running overnight."),
      ("Abort", "Stops the run. Films already saved stay saved.")), art_batch),
    ("Batch Save", "Batch Save: good to know",
     "Freddy checks a few things for you before it saves each film.",
     (("Not ready", "A film that still needs a choice is listed with the reason, and left out."),
      ("Prepare", "A film with no stored settings is opened once to prepare it. Then it can be batched."),
      ("Already there", "If the new file exists, you choose: Replace, Keep both or Skip."),
      ("Looking after you", "A report is written beside each new video, and Freddy waits if a drive runs hot.")), art_batch_notes),
    (None, "You are ready to begin",
     "Start by opening a film.",
     (("Open a film", "File > Projects (Ctrl+O) lists your films. Choose one to start."),
      ("Move around", "Click a tab, or press Ctrl+1, 2, 3 or 4."),
      ("Your work is kept", "Every film is a project, so you can close it and carry on another day."),
      ("This tour", "Help > Getting Started shows it again whenever you like.")), art_ready),
)


def show_getting_started(app, on_close=None, show_at_startup=True, on_startup_change=None):
    """Open the window (a floating window over `app`) and return it. on_close runs once, when
    it is closed by NEXT's last page or the window's own close button. The Show at Startup tick
    box starts as `show_at_startup` and calls on_startup_change(True or False) when changed."""
    try:
        px = ctk.ScalingTracker.get_widget_scaling(app) or 1.0
    except Exception:
        px = 1.0
    dialog = ctk.CTkToplevel(app, fg_color=BG)
    dialog.title("Getting Started - Little Freddy")
    dialog.resizable(False, False)
    dialog.withdraw()
    state = {"page": 0, "done": False}

    pad = 20
    heading = tk.Canvas(dialog, width=round(WIDTH * px), height=round(45 * px), bg=BG, highlightthickness=0, bd=0)
    heading.pack(padx=pad, pady=(16, 0))
    title = ctk.CTkLabel(dialog, text="", anchor="w", font=ctk.CTkFont(size=22, weight="bold"))
    title.pack(fill="x", padx=pad + 4, pady=(12, 8))
    art = tk.Canvas(dialog, width=round(WIDTH * px), height=round(ART_H * px), bg=BG, highlightthickness=0, bd=0)
    art.pack(padx=pad)
    lead = ctk.CTkLabel(dialog, text="", anchor="nw", justify="left", wraplength=WIDTH - 8, height=44,
                        text_color=TEXT, font=ctk.CTkFont(size=14))
    lead.pack(fill="x", padx=pad + 4, pady=(12, 6))
    points = ctk.CTkFrame(dialog, fg_color="transparent", height=150)
    points.pack(fill="x", padx=pad + 4)
    points.pack_propagate(False)
    # A page with no heading (the FFmpeg page) moves up, and its spare room goes here instead,
    # above the buttons, so the window and NEXT stay put (Adrian, 3 Dec 2026).
    gap = tk.Frame(dialog, height=round(45 * px) + 16, bg=BG)
    foot = ctk.CTkFrame(dialog, fg_color="transparent")
    foot.pack(fill="x", padx=pad + 4, pady=(10, 16))
    dots = tk.Canvas(foot, width=round(len(PAGES) * 22 * px), height=round(16 * px), bg=BG,
                     highlightthickness=0, bd=0)
    dots.pack(side="left")
    startup_var = tk.BooleanVar(value=bool(show_at_startup))
    startup = ctk.CTkCheckBox(foot, text="Show at Startup", variable=startup_var, text_color=TEXT,
                              font=ctk.CTkFont(size=13), checkbox_width=20, checkbox_height=20,
                              command=lambda: on_startup_change and on_startup_change(startup_var.get()))
    startup.pack(side="left", padx=(24, 0))
    nxt = ctk.CTkButton(foot, text="NEXT", width=130, height=38, corner_radius=10,
                        font=ctk.CTkFont(size=15, weight="bold"), text_color="#ffffff")
    nxt.pack(side="right")
    back = ctk.CTkButton(foot, text="Back", width=90, height=38, corner_radius=10, fg_color=CARD_2,
                         hover_color="#24305a", text_color=TEXT, font=ctk.CTkFont(size=14))
    back.pack(side="right", padx=(0, 10))

    def finish():
        if state["done"]:
            return
        state["done"] = True
        try:
            dialog.destroy()
        except tk.TclError:
            pass
        if on_close:
            on_close()

    def show(n):
        state["page"] = n
        tab, head, opening, items, picture = PAGES[n]
        plain = tab in (None, "")
        colour = BLUE if plain else (WINDOWS[tab][0] if isinstance(tab, str) else TABS[tab][1])
        hover = mix(colour, "#ffffff", 0.18)
        heading.delete("all")
        draw_heading(Pen(heading, px), tab)
        if tab == "":
            heading.pack_forget()
            if not gap.winfo_manager():
                gap.pack(before=foot)
        else:
            gap.pack_forget()
            if not heading.winfo_manager():
                heading.pack(padx=pad, pady=(16, 0), before=title)
        title.configure(text=head, text_color=TEXT if plain else colour)
        art.delete("all")
        picture(Pen(art, px))
        lead.configure(text=opening)
        for child in points.winfo_children():
            child.destroy()
        for term, text in items:
            row = ctk.CTkFrame(points, fg_color="transparent")
            row.pack(fill="x", pady=(0, 7))
            tcol = next((t[1] for t in TABS if t[0] == term), colour)
            ctk.CTkLabel(row, text=term, width=150, anchor="nw", justify="left", text_color=tcol,
                         font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", anchor="n")
            ctk.CTkLabel(row, text=text, anchor="nw", justify="left", wraplength=WIDTH - 180,
                         text_color=TEXT, font=ctk.CTkFont(size=13)).pack(side="left", anchor="n", fill="x",
                                                                          expand=True)
        dots.delete("all")
        for i in range(len(PAGES)):
            x = (11 + i * 22) * px
            r = (5 if i == n else 3.5) * px
            dots.create_oval(x - r, 8 * px - r, x + r, 8 * px + r, outline="",
                             fill=colour if i == n else DISABLED)
        last = n == len(PAGES) - 1
        nxt.configure(text="FINISH" if last else "NEXT", fg_color=colour, hover_color=hover)
        back.configure(state="normal" if n else "disabled", text_color=TEXT if n else DISABLED)

    def go_next():
        if state["page"] >= len(PAGES) - 1:
            finish()
        else:
            show(state["page"] + 1)

    def go_back():
        if state["page"] > 0:
            show(state["page"] - 1)

    nxt.configure(command=go_next)
    back.configure(command=go_back)
    dialog.bind("<Right>", lambda _e: go_next())
    dialog.bind("<Return>", lambda _e: go_next())
    dialog.bind("<Left>", lambda _e: go_back())
    dialog.bind("<Escape>", lambda _e: finish())
    dialog.protocol("WM_DELETE_WINDOW", finish)

    show(0)
    dialog.update_idletasks()
    width, height = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
    x = app.winfo_rootx() + (app.winfo_width() - width) // 2
    y = app.winfo_rooty() + (app.winfo_height() - height) // 2
    dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    settle = getattr(app, "_show_settled", None)
    if settle:                       # Freddy's own flash-free way of showing a dialog
        settle(dialog)
    else:
        dialog.transient(app)
        dialog.deiconify()
    front = getattr(app, "_bring_to_front", None)
    dialog.after(10, (lambda: front(dialog)) if front else dialog.lift)
    dialog.after(60, nxt.focus_set)
    return dialog


if __name__ == "__main__":          # a quick look: python jj_getting_started_ctk.py
    ctk.set_appearance_mode("dark")
    root = ctk.CTk()
    root.geometry("900x700")
    root.configure(fg_color=BG)
    show_getting_started(root, on_close=root.destroy)
    root.mainloop()
