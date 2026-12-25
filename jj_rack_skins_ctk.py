"""
Skin Design Studio, CustomTkinter edition - textured panels and the controls drawn on
them, taken unchanged from LEVELS MAGIC 0.55.W.

Copy into the app: jj_rack_skins.py, this file, jj_stylish_dashboard_ctk.py and
the art folder. Run this file for a demo window.

A Panel is a canvas painted with the skin's surround and faceplates. Its controls
are pictures on that canvas, so the wood or metal shows round them. Screens
(lists, logs, graphs) and text boxes are ordinary widgets set into the panel.

Sizes are written in design units and multiplied by Rack.scale (the Windows
display scaling).
"""

import json
import os
import sys
import types
import tkinter as tk

import customtkinter as ctk
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageTk

import jj_stylish_dashboard_ctk as jj
from jj_rack_skins import (DEFAULT_SKIN, SCREEN, SKINS, SS, _picture, gloss, hexed, register_skin,
                           tokens, load_skins)

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(HERE, "art")


METERS = ("Upright", "Horizontal")


class Rack:
    """The skin in use, and everything that has to be repainted when it changes."""

    def __init__(self, window, skin, scale, slider=None, knob=None, jog=None, button=None):
        self.window = window
        self.button = button if button in BUTTONS else DEFAULT_BUTTON
        self.jog = jog if jog in JOG_WHEELS else DEFAULT_JOG
        self.jog_wheels = []        # filled by mount_wheel
        self.meters = METERS        # which meters demo_panels shows
        self.knob = knob if knob in KNOBS else DEFAULT_KNOB
        self.slider = slider if slider in SLIDERS else DEFAULT_SLIDER
        self.name = skin if skin in SKINS else DEFAULT_SKIN
        self.scale = scale
        self.panels = []
        self.followers = []         # called with the new skin after a change
        self._textures = {}
        self._fonts = {}
        self._size = (max(2000, window.winfo_screenwidth() + 200), max(1500, window.winfo_screenheight() + 400))

    @property
    def skin(self):
        return SKINS[self.name]

    def u(self, value):
        return int(round(value * self.scale))

    def texture(self, kind):
        key = (self.name, kind)
        if key not in self._textures:
            self._textures[key] = self.skin[kind](*self._size).convert("RGB")
        return self._textures[key]

    def font(self, size, face="bahnschrift.ttf"):
        bold = face == "bahnschrift.ttf" and bool(self.skin.get("bold"))
        key = (size, face, bold)
        if key not in self._fonts:
            path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", face)
            try:
                self._fonts[key] = ImageFont.truetype(path, max(6, int(round(size * self.scale * SS))))
            except OSError:
                self._fonts[key] = ImageFont.load_default(size * self.scale * SS)
            if bold:
                try:                        # Bahnschrift holds its weights in one file
                    self._fonts[key].set_variation_by_name("Bold")
                except (OSError, ValueError, AttributeError, NotImplementedError):
                    pass
        return self._fonts[key]

    def set_slider(self, name):
        if name not in SLIDERS or name == self.slider:
            return
        self.slider = name
        for panel in self.panels:
            for control in panel.controls:
                if isinstance(control, Fader):
                    control.draw()

    def refresh(self, kinds=()):
        """Repaint after the skin in use was altered. `kinds` are the textures
        ("frame", "face") that have to be made again."""
        for kind in kinds:
            self._textures.pop((self.name, kind), None)
        for panel in self.panels:
            panel.paint()
        for follow in self.followers:
            follow(self.skin)

    def set_knob(self, name):
        if name not in KNOBS or name == self.knob:
            return
        self.knob = name
        for panel in self.panels:
            for control in panel.controls:
                if isinstance(control, Knob):
                    control.draw()

    def set_button(self, name):
        if name not in BUTTONS or name == self.button:
            return
        self.button = name
        for panel in self.panels:
            for control in panel.controls:
                if isinstance(control, Button):
                    control.draw()

    def set_jog(self, name):
        if name not in JOG_WHEELS or name == self.jog:
            return
        self.jog = name
        for wheel in self.jog_wheels:
            wheel.set_style(name)

    def set_skin(self, name):
        if name not in SKINS or name == self.name:
            return
        self.name = name
        for panel in self.panels:
            panel.paint()
        for follow in self.followers:
            follow(self.skin)


def _mask(w, h, radius):
    big = Image.new("L", (w * 3, h * 3), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius * 3, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def _edge(image, box, radius, raised, width):
    """A lit top edge and a shaded bottom edge (the other way round when sunk)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4:
        return
    ring = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius * 2, outline=255, width=width * 2)
    ring = ring.resize((w, h), Image.LANCZOS)
    top, bottom = ((255, 90), (0, 190)) if raised else ((0, 190), (255, 70))
    for (shade, alpha), part in ((top, (0, 0, w, h // 2)), (bottom, (0, h // 2, w, h))):
        mask = Image.new("L", (w, h), 0)
        mask.paste(ring.crop(part).point(lambda v, a=alpha: v * a // 255), part[:2])
        image.paste((shade, shade, shade), box, mask)


def _screw(image, x, y, r, turn):
    size = r * 8
    shot = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(shot)
    middle = size / 2
    for i in range(r * 4, 0, -2):
        v = int(70 + 150 * (1 - i / (r * 4)))
        d.ellipse((middle - i, middle - i, middle + i, middle + i), fill=(v, v, v + 4, 255))
    for angle in (turn, turn + np.pi / 2):
        dx, dy = np.cos(angle) * r * 2.4, np.sin(angle) * r * 2.4
        d.line((middle - dx, middle - dy, middle + dx, middle + dy), fill=(30, 30, 32, 255), width=max(2, r))
    shot = shot.resize((r * 2, r * 2), Image.LANCZOS)
    image.paste(shot, (x - r, y - r), shot)


class Panel(tk.Canvas):
    """`arrange(panel, width, height)`, sizes in design units, places the controls
    and returns (faceplates, screens): lists of boxes (x0, y0, x1, y1)."""

    def __init__(self, parent, rack, arrange, width=100, height=100):
        super().__init__(parent, width=rack.u(width), height=rack.u(height), highlightthickness=0, bd=0,
                         bg=SCREEN)
        self.rack = rack
        self.arrange = arrange
        self.controls = []
        self.faces, self.screens = [], []
        self.after_paint = []       # widgets that need the picture behind them
        self._job = None
        self._image = None
        self.picture = None
        rack.panels.append(self)
        self.bind("<Configure>", lambda _e: self.later())
        self.bind("<Button-1>", lambda _e: self.focus_set(), add="+")

    def later(self):
        if not self._job:
            self._job = self.after_idle(self.paint)

    def size(self):
        s = self.rack.scale
        width = max(self.winfo_width(), int(self.cget("width")))
        height = max(self.winfo_height(), int(self.cget("height")))
        return width / s, height / s

    def paint(self):
        self._job = None
        if self.winfo_width() < 20:
            return
        rack, u = self.rack, self.rack.u
        width, height = self.size()
        self.faces, self.screens = self.arrange(self, width, height)
        tall = max([self.winfo_height()] + [u(f[3] + 8) for f in self.faces])
        wide = self.winfo_width()
        self.configure(scrollregion=(0, 0, wide, tall))
        top = self.winfo_toplevel()
        ox = max(0, self.winfo_rootx() - top.winfo_rootx())
        oy = max(0, self.winfo_rooty() - top.winfo_rooty() + int(self.canvasy(0)))
        frame = rack.texture("frame")
        ox, oy = min(ox, frame.width - wide), min(oy, frame.height - tall)
        image = frame.crop((max(0, ox), max(0, oy), max(0, ox) + wide, max(0, oy) + tall))
        face = rack.texture("face")
        shade = Image.new("L", image.size, 0)
        for box in self.faces:
            ImageDraw.Draw(shade).rounded_rectangle((u(box[0]), u(box[1] + 4), u(box[2]), u(box[3] + 4)),
                                                    u(14), fill=180)
        image.paste((0, 0, 0), (0, 0), shade.filter(ImageFilter.GaussianBlur(u(6))))
        turn = np.random.default_rng(3)
        for box in self.faces:
            x0, y0, x1, y1 = (u(v) for v in box)
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            w, h = x1 - x0, y1 - y0
            x = min(max(0, ox + x0), face.width - w)
            y = min(max(0, oy + y0), face.height - h)
            image.paste(face.crop((x, y, x + w, y + h)), (x0, y0), _mask(w, h, u(14)))
            _edge(image, (x0, y0, x1, y1), u(14), True, max(2, u(2)))
            inset = u(12)
            for sx in (x0 + inset, x1 - inset):
                for sy in (y0 + inset, y1 - inset):
                    _screw(image, sx, sy, max(4, u(5)), turn.random() * np.pi)
        for box in self.screens:
            x0, y0, x1, y1 = (u(v) for v in box)
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            image.paste((10, 11, 12), (x0, y0), _mask(x1 - x0, y1 - y0, u(8)))
            _edge(image, (x0, y0, x1, y1), u(8), False, max(2, u(2)))
        self.picture = image
        self._image = ImageTk.PhotoImage(image, master=self)
        self.delete("back")
        self.create_image(0, 0, anchor="nw", image=self._image, tags="back")
        self.tag_lower("back")
        for control in self.controls:
            control.draw()
        for follow in self.after_paint:
            follow()


class Window:
    """An ordinary widget set into a panel."""

    def __init__(self, panel, widget):
        self.panel, self.widget = panel, widget
        self.width = 0
        self.item = panel.create_window(0, 0, anchor="nw", window=widget)

    def place(self, x, y, w, h):
        u = self.panel.rack.u
        self.width = max(1, u(w))
        self.panel.coords(self.item, u(x), u(y))
        self.panel.itemconfigure(self.item, width=max(1, u(w)), height=max(1, u(h)))

    def show(self, visible):
        self.panel.itemconfigure(self.item, state="normal" if visible else "hidden")


# ------------------------------------------------------------------ controls
class Control:
    """One drawn thing. configure() takes the same words as the widget it replaces."""

    pad = 8                 # room round the control for its shadow
    clickable = False

    def __init__(self, panel):
        self.panel, self.rack = panel, panel.rack
        self.box = None
        self.state = "normal"
        self.visible = True
        self._photo = None
        self.item = panel.create_image(0, 0, anchor="nw")
        panel.controls.append(self)
        if self.clickable:
            panel.tag_bind(self.item, "<Enter>", lambda _e: self._pointer(True))
            panel.tag_bind(self.item, "<Leave>", lambda _e: self._pointer(False))
            panel.tag_bind(self.item, "<ButtonPress-1>", self.press)
            panel.tag_bind(self.item, "<B1-Motion>", self.drag)
            panel.tag_bind(self.item, "<ButtonRelease-1>", self.release)

    def _pointer(self, over):
        self.panel.configure(cursor="hand2" if over and self.state == "normal" else "")

    def place(self, x, y, w, h):
        self.box = (x, y, w, h)

    def show(self, visible):
        self.visible = visible
        self.panel.itemconfigure(self.item, state="normal" if visible else "hidden")

    def configure(self, **words):
        for key, value in words.items():
            setattr(self, key, value)
        self.draw()

    def draw(self):
        if not self.box or not self.panel.picture:
            return
        x, y, w, h = self.box
        u, pad = self.rack.u, self.pad
        size = (max(1, u(w + 2 * pad)), max(1, u(h + 2 * pad)))
        big = Image.new("RGBA", (size[0] * SS, size[1] * SS), (0, 0, 0, 0))
        self.render(big, ImageDraw.Draw(big), self.rack.scale * SS, w, h)
        self._photo = ImageTk.PhotoImage(big.resize(size, Image.LANCZOS), master=self.panel)
        self.panel.coords(self.item, u(x - pad), u(y - pad))
        self.panel.itemconfigure(self.item, image=self._photo, state="normal" if self.visible else "hidden")

    def render(self, image, d, k, w, h):
        """Draw onto `image`; a design unit is k pixels and (pad, pad) is the corner."""

    def press(self, event):
        pass

    def drag(self, event):
        pass

    def release(self, event):
        pass

    # helpers for render()
    def _at(self, k, *values):
        return tuple((v + self.pad) * k for v in values)

    def _words(self, d, k, x, y, words, size, colour, anchor="lm", face="bahnschrift.ttf", emboss=True):
        font = self.rack.font(size, face)
        if emboss:
            under = (255, 255, 255, 120) if sum(colour[:3]) < 300 else (0, 0, 0, 170)
            d.text(self._at(k, x, y + 1), words, font=font, fill=under, anchor=anchor)
        d.text(self._at(k, x, y), words, font=font, fill=tuple(colour), anchor=anchor)

    def _fit(self, words, size, face, width, keep_end=False):
        """Shorten with an ellipsis until it fits."""
        font = self.rack.font(size, face)
        limit = width * self.rack.scale * SS
        if font.getlength(words) <= limit:
            return words
        while words and font.getlength(words + "\u2026") > limit:
            words = words[1:] if keep_end else words[:-1]
        return "\u2026" + words if keep_end else words + "\u2026"

    def _block(self, image, k, box, radius, top, bottom, raised=True, shadow=True, alpha=255):
        x0, y0, x1, y1 = (int(round(v)) for v in self._at(k, *box))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        r = int(radius * k)
        if shadow:
            layer = Image.new("L", image.size, 0)
            ImageDraw.Draw(layer).rounded_rectangle((x0, y0 + int(3 * k), x1, y1 + int(3 * k)), r, fill=150)
            layer = layer.filter(ImageFilter.GaussianBlur(2.5 * k))
            dark = Image.new("RGBA", image.size, (0, 0, 0, 0))
            dark.putalpha(layer)
            image.alpha_composite(dark)
        body = gloss(x1 - x0, y1 - y0, top, bottom, 5).convert("RGBA")
        _edge(body, (0, 0, x1 - x0, y1 - y0), r, raised, max(1, int(1.5 * k)))
        body.putalpha(_mask(x1 - x0, y1 - y0, r).point(lambda v: v * alpha // 255))
        image.alpha_composite(body, (x0, y0))


class Label(Control):
    def __init__(self, panel, text="", size=12, faint=False, anchor="lm", face="bahnschrift.ttf"):
        super().__init__(panel)
        self.text, self.size_, self.faint, self.anchor, self.face = text, size, faint, anchor, face

    def configure(self, **words):
        words.pop("text_color", None)       # the skin chooses the colours
        super().configure(**words)

    def render(self, image, d, k, w, h):
        colour = self.rack.skin["faint" if self.faint else "ink"]
        x = {"lm": 0, "mm": w / 2, "rm": w}[self.anchor]
        lines = str(self.text).split("\n")
        for i, line in enumerate(lines):
            line = self._fit(line, self.size_, self.face, w)
            self._words(d, k, x, h / 2 + (i - (len(lines) - 1) / 2) * (self.size_ + 2), line, self.size_,
                        colour, self.anchor, self.face)


class Display(Control):
    """A lit window showing a value or a name."""

    def __init__(self, panel, text="", size=13, anchor="lm", keep_end=False):
        super().__init__(panel)
        self.text, self.size_, self.anchor, self.keep_end = text, size, anchor, keep_end

    def configure(self, **words):
        words.pop("text_color", None)
        super().configure(**words)

    def render(self, image, d, k, w, h, words=None, arrow=False):
        skin = self.rack.skin
        self._block(image, k, (0, 0, w, h), 4, skin["lcd_bg"], skin["lcd_bg"], False, False)
        room = w - 16 - (14 if arrow else 0)
        words = self._fit(str(self.text if words is None else words), self.size_, "consolab.ttf", room,
                          self.keep_end)
        x = {"lm": 8, "mm": w / 2, "rm": w - 8}[self.anchor]
        colour = skin["lcd"] if self.state == "normal" else tuple(c // 2 for c in skin["lcd"])
        glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        font = self.rack.font(self.size_, "consolab.ttf")
        ImageDraw.Draw(glow).text(self._at(k, x, h / 2), words, font=font, fill=colour + (190,), anchor=self.anchor)
        image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(1.8 * k)))
        ImageDraw.Draw(image).text(self._at(k, x, h / 2), words, font=font, fill=colour, anchor=self.anchor)
        if arrow:
            cx, cy = w - 13, h / 2
            ImageDraw.Draw(image).polygon([self._at(k, cx - 4, cy - 2), self._at(k, cx + 4, cy - 2),
                                           self._at(k, cx, cy + 3)], fill=colour)


class Choice(Display):
    """A display that drops down a list."""

    clickable = True

    def __init__(self, panel, variable, values=(), command=None, size=13):
        super().__init__(panel, size=size)
        self.variable, self.values, self.command = variable, list(values), command
        variable.trace_add("write", lambda *_: self.draw())

    def render(self, image, d, k, w, h):
        super().render(image, d, k, w, h, self.variable.get(), arrow=True)

    def release(self, _event):
        if self.state != "normal":
            return
        menu = jj.dark_menu(self.panel)
        for value in self.values:
            menu.add_command(label=value, command=lambda v=value: self._choose(v))
        x, y, _w, h = self.box
        u = self.rack.u
        try:
            menu.tk_popup(self.panel.winfo_rootx() + u(x),
                          self.panel.winfo_rooty() + u(y + h) - int(self.panel.canvasy(0)))
        finally:
            menu.grab_release()

    def _choose(self, value):
        self.variable.set(value)
        if self.command:
            self.command(value)


class Button(Control):
    """A push button. `tint` colours it; with `variable` it is one of a set and shows
    when the variable holds `value`. Its look is the rack's `button` (see BUTTONS),
    unless `style` names one for this button alone."""

    clickable = True

    def __init__(self, panel, text, command=None, tint=None, variable=None, value=None, size=12, style=None):
        super().__init__(panel)
        self.text, self.command, self.tint = text, command, tint
        self.variable, self.value, self.size_, self.style = variable, value, size, style
        self._down = False
        if variable is not None:
            variable.trace_add("write", lambda *_: self.draw())

    def render(self, image, d, k, w, h):
        off = self.state != "normal"
        lit = None if self.variable is None else self.variable.get() == self.value
        tint = None if off else self.tint
        design = BUTTONS.get(self.style or self.rack.button, _studio_button)
        ink, shift, lamp = design(self, image, k, w, h, tint, off, lit)
        d = ImageDraw.Draw(image)
        words = self._fit(self.text, self.size_, "bahnschrift.ttf", w - (24 if lamp else 8))
        face = "seguisym.ttf" if words[:1] in ("\u25b6", "\u25a0") else "bahnschrift.ttf"
        if lamp:
            colour = self.rack.skin["lit"] if lit else (72, 42, 30)
            cx, cy = 12, h / 2 + shift
            if lit:
                d.ellipse(self._at(k, cx - 6, cy - 6, cx + 6, cy + 6), fill=colour + (80,))
            d.ellipse(self._at(k, cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5), fill=colour, outline=(0, 0, 0))
        self._words(d, k, w / 2 + (8 if lamp else 0), h / 2 + shift, words, self.size_, ink, "mm", face)

    def press(self, _event):
        if self.state == "normal":
            self._down = True
            self.draw()

    def release(self, event):
        if not self._down:
            return
        self._down = False
        self.draw()
        x, y, w, h = self.box
        s = self.rack.scale
        px, py = self.panel.canvasx(event.x) / s, self.panel.canvasy(event.y) / s
        if not (x <= px <= x + w and y <= py <= y + h):
            return
        if self.variable is not None:
            self.variable.set(self.value)
        if self.command:
            self.command()


class Dot(Control):
    """A radio button or tick box."""

    clickable = True

    def __init__(self, panel, text, variable, value=None, command=None):
        super().__init__(panel)
        self.text, self.variable, self.value, self.command = text, variable, value, command
        variable.trace_add("write", lambda *_: self.draw())

    def render(self, image, d, k, w, h):
        tick = self.value is None
        on = bool(self.variable.get()) if tick else self.variable.get() == self.value
        off = self.state != "normal"
        lit = (130, 130, 134) if off else self.rack.skin["lit"]
        cy = h / 2
        box = self._at(k, 1, cy - 8, 17, cy + 8)
        if tick:
            d.rounded_rectangle(box, 3 * k, fill=(10, 10, 10), outline=(150, 150, 150), width=int(k))
            if on:
                d.line([self._at(k, 5, cy), self._at(k, 8, cy + 4), self._at(k, 14, cy - 5)], fill=lit,
                       width=int(2.5 * k))
        else:
            d.ellipse(box, fill=(10, 10, 10), outline=(150, 150, 150), width=int(k))
            if on:
                d.ellipse(self._at(k, 5, cy - 4, 13, cy + 4), fill=lit)
        colour = self.rack.skin["faint" if off else "ink"]
        self._words(d, k, 26, cy, self._fit(self.text, 12.5, "bahnschrift.ttf", w - 26), 12.5, colour)

    def release(self, _event):
        if self.state != "normal":
            return
        self.variable.set(not self.variable.get() if self.value is None else self.value)
        if self.command:
            self.command()


class Fader(Control):
    """A horizontal slider. Its design is the rack's `slider` (see SLIDERS), unless
    `style` names one for this slider alone."""

    pad = 18
    clickable = True
    ribs = (150, 236, 250, 200, 150, 110, 70, 225, 70, 110, 160, 196, 214, 188, 132, 90)

    def __init__(self, panel, variable, low=0.0, high=100.0, steps=100, marks=(), command=None, style=None):
        super().__init__(panel)
        self.style = style
        self.variable, self.low, self.high = variable, low, high
        self.steps, self.marks, self.command = steps, marks, command
        variable.trace_add("write", lambda *_: self.draw())

    def render(self, image, d, k, w, h):
        share = (float(self.variable.get()) - self.low) / (self.high - self.low)
        SLIDERS.get(self.style or self.rack.slider, _studio)(self, image, d, k, w, h, min(1.0, max(0.0, share)))

    def _go(self, event):
        x, _y, w, _h = self.box
        share = (self.panel.canvasx(event.x) / self.rack.scale - x - 16) / max(1, w - 32)
        share = round(min(1.0, max(0.0, share)) * self.steps) / self.steps
        value = self.low + share * (self.high - self.low)
        if value != self.variable.get():
            self.variable.set(value)
            if self.command:
                self.command(value)

    def press(self, event):
        if self.state == "normal":
            self._go(event)

    drag = press


# ------------------------------------------------------------------ slider designs
def _studio(self, image, d, k, w, h, share):
    skin = self.rack.skin
    off = self.state != "normal"
    self._block(image, k, (0, 0, w, 34), 4, (14, 14, 16), (44, 44, 47), False, False)
    d = ImageDraw.Draw(image)
    x0, x1, y = 16, w - 16, 17
    for i in range(41):
        x = x0 + (x1 - x0) * i / 40
        long = i % 10 == 0
        tall = 7 if long else (5 if i % 5 == 0 else 3)
        for side in (-1, 1):
            d.line(self._at(k, x, y + side * 6, x, y + side * (6 + tall)),
                   fill=(214, 208, 190) if long else (132, 128, 118), width=max(1, int(k)))
    d.rounded_rectangle(self._at(k, x0 - 4, y - 3, x1 + 4, y + 3), 3 * k, fill=(0, 0, 0))
    d.line(self._at(k, x0, y + 3, x1, y + 3), fill=(118, 118, 122), width=max(1, int(k)))
    for i, mark in enumerate(self.marks):
        x = x0 + (x1 - x0) * i / max(1, len(self.marks) - 1)
        self._words(d, k, x, 42, mark, 9, skin["faint"], "mm")
    cx = x0 + (x1 - x0) * share
    left, top, right, bottom = (int(round(v)) for v in self._at(k, cx - 13, y - 16, cx + 13, y + 16))
    layer = Image.new("L", image.size, 0)
    ImageDraw.Draw(layer).rounded_rectangle((left, top + int(5 * k), right, bottom + int(5 * k)), 3 * k,
                                            fill=200)
    dark = Image.new("RGBA", image.size, (0, 0, 0, 0))
    dark.putalpha(layer.filter(ImageFilter.GaussianBlur(3 * k)))
    image.alpha_composite(dark)
    cw, ch = right - left, bottom - top
    column = np.interp(np.linspace(0, len(self.ribs) - 1, cw), np.arange(len(self.ribs)), self.ribs)
    v = column[None, :] * np.linspace(1.08, 0.82, ch)[:, None] * (0.55 if off else 1.0)
    cap = _picture(np.stack([v, v * 0.985, v * 0.95], axis=2)).convert("RGBA")
    _edge(cap, (0, 0, cw, ch), int(3 * k), True, max(1, int(1.5 * k)))
    cap.putalpha(_mask(cw, ch, int(3 * k)))
    image.alpha_composite(cap, (left, top))
    ImageDraw.Draw(image).line(self._at(k, cx, y - 14, cx, y + 14),
                               fill=(120, 110, 104) if off else (190, 30, 24), width=int(2 * k))


# Each is draw(fader, image, d, k, w, h, share). All keep the same footprint: a
# 34-unit plate, travel from x=16 to x=w-16, and the marks' names at y=42.
def _marks(fader, d, k, w, colour=None):
    for i, mark in enumerate(fader.marks):
        x = 16 + (w - 32) * i / max(1, len(fader.marks) - 1)
        fader._words(d, k, x, 42, mark, 9, colour or fader.rack.skin["faint"], "mm")


def _shadow(image, k, box, radius, drop=4):
    x0, y0, x1, y1 = box
    layer = Image.new("L", image.size, 0)
    ImageDraw.Draw(layer).rounded_rectangle((x0, y0 + int(drop * k), x1, y1 + int(drop * k)), radius, fill=190)
    dark = Image.new("RGBA", image.size, (0, 0, 0, 0))
    dark.putalpha(layer.filter(ImageFilter.GaussianBlur(3 * k)))
    image.alpha_composite(dark)


def _glow(image, k, shape, box, colour, blur=3, alpha=170):
    layer = Image.new("RGBA", image.size, tuple(colour) + (0,))
    mask = Image.new("L", image.size, 0)
    getattr(ImageDraw.Draw(mask), shape)(box, fill=alpha)
    layer.putalpha(mask.filter(ImageFilter.GaussianBlur(blur * k)))
    image.alpha_composite(layer)


def _metal(image, k, box, radius, shades, tint=(1.0, 1.0, 1.0), upright=True):
    """A block shaded by a row of grey levels, across it (upright ribs) or down it."""
    left, top, right, bottom = (int(round(v)) for v in box)
    w, h = right - left, bottom - top
    if w < 2 or h < 2:
        return
    count = w if upright else h
    line = np.interp(np.linspace(0, len(shades) - 1, count), np.arange(len(shades)), shades)
    v = np.tile(line, (h, 1)) if upright else np.tile(line[:, None], (1, w))
    block = _picture(np.stack([v * t for t in tint], axis=2)).convert("RGBA")
    _edge(block, (0, 0, w, h), int(radius), True, max(1, int(1.5 * k)))
    block.putalpha(_mask(w, h, int(radius)))
    image.alpha_composite(block, (left, top))


def _box(fader, k, *values):
    return tuple(int(round(v)) for v in fader._at(k, *values))


def _chrome_knob(self, image, d, k, w, h, share):
    off = self.state != "normal"
    x0, x1, y = 16, w - 16, 17
    cx = x0 + (x1 - x0) * share
    d.rounded_rectangle(self._at(k, x0 - 6, y - 5, x1 + 6, y + 5), 5 * k, fill=(6, 6, 7),
                        outline=(120, 122, 128), width=max(1, int(k)))
    if share > 0 and not off:
        d.rounded_rectangle(self._at(k, x0 - 2, y - 2, max(x0, cx) + 2, y + 2), 2 * k, fill=self.rack.skin["lit"])
    _marks(self, d, k, w)
    r = 15
    _shadow(image, k, _box(self, k, cx - r, y - r, cx + r, y + r), r * k, 5)
    size = int(round(2 * r * k))
    yy, xx = (np.mgrid[0:size, 0:size] - (size - 1) / 2) / (size / 2)
    radius, angle = np.hypot(xx, yy), np.arctan2(yy, xx)
    # turned metal: highlights fanning from the centre, inside a bevelled rim
    face = 168 + 62 * np.cos(2 * (angle + 0.8)) + 20 * np.cos(4 * angle) + 7 * np.sin(radius * 70)
    rim = 150 - 90 * (xx + yy) / 1.42
    v = np.where(radius > 0.76, rim, face) * (0.55 if off else 1.0)
    knob = _picture(np.stack([v, v * 1.005, v * 1.03], axis=2)).convert("RGBA")
    knob.putalpha(_mask(size, size, size // 2))
    image.alpha_composite(knob, _box(self, k, cx - r, y - r))
    ImageDraw.Draw(image).ellipse(self._at(k, cx - 3, y - 12, cx + 3, y - 6),
                                  fill=(110, 110, 114) if off else self.rack.skin["lit"], outline=(20, 20, 22))


def _led_ladder(self, image, d, k, w, h, share):
    off = self.state != "normal"
    lit = (120, 120, 124) if off else self.rack.skin["lit"]
    self._block(image, k, (0, 0, w, 34), 4, (8, 8, 9), (22, 22, 24), False, False)
    d = ImageDraw.Draw(image)
    x0, x1, y = 16, w - 16, 17
    count = max(10, int((x1 - x0) // 9))
    step = (x1 - x0) / count
    for i in range(count):
        left = x0 + i * step + 1.2
        on = (i + 0.5) / count <= share
        tall = 6 + 5 * i / (count - 1)          # the ladder rises towards the loud end
        box = self._at(k, left, y - tall, left + step - 2.4, y + tall)
        if on:
            _glow(image, k, "rectangle", box, lit, 2.5, 140)
            d = ImageDraw.Draw(image)
        d.rectangle(box, fill=lit if on else tuple(30 + c // 9 for c in lit))
    cx = x0 + (x1 - x0) * share
    box = _box(self, k, cx - 5, y - 16, cx + 5, y + 16)
    _shadow(image, k, box, 2 * k)
    _metal(image, k, box, 2 * k, (110, 230, 250, 170, 90), (0.55,) * 3 if off else (1.0, 1.0, 1.02))
    _marks(self, ImageDraw.Draw(image), k, w)


def _neon_tube(self, image, d, k, w, h, share):
    off = self.state != "normal"
    lit = (120, 120, 124) if off else self.rack.skin["lit"]
    x0, x1, y = 16, w - 16, 17
    cx = x0 + (x1 - x0) * share
    d.rounded_rectangle(self._at(k, x0 - 10, y - 10, x1 + 10, y + 10), 10 * k, fill=(10, 11, 13),
                        outline=(150, 156, 166), width=max(1, int(1.2 * k)))
    if share > 0:
        box = self._at(k, x0 - 6, y - 5, max(x0 + 4, cx), y + 5)
        _glow(image, k, "rectangle", box, lit, 5, 190)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle(box, 5 * k, fill=lit)
        d.line(self._at(k, x0 - 2, y - 1, max(x0, cx - 3), y - 1),
               fill=tuple((c + 510) // 3 for c in lit), width=max(1, int(2 * k)))
    # the shine along the top of the glass
    _glow(image, k, "rectangle", self._at(k, x0 - 4, y - 8, x1 + 4, y - 6), (255, 255, 255), 0.8, 90)
    box = _box(self, k, cx - 7, y - 15, cx + 7, y + 15)
    _shadow(image, k, box, 7 * k)
    _metal(image, k, box, 7 * k, (90, 200, 250, 160, 70), (0.55,) * 3 if off else (0.96, 0.98, 1.0))
    d = ImageDraw.Draw(image)
    d.line(self._at(k, cx, y - 8, cx, y + 8), fill=lit, width=max(1, int(2 * k)))
    _marks(self, d, k, w)


def _radio_dial(self, image, d, k, w, h, share):
    off = self.state != "normal"
    self._block(image, k, (0, 0, w, 34), 3, (250, 238, 200), (224, 204, 150), False, False)
    d = ImageDraw.Draw(image)
    x0, x1 = 16, w - 16
    ink = (64, 44, 26)
    d.line(self._at(k, x0, 20, x1, 20), fill=ink, width=max(1, int(k)))
    for i in range(51):
        x = x0 + (x1 - x0) * i / 50
        tall = 11 if i % 10 == 0 else 8 if i % 5 == 0 else 4
        d.line(self._at(k, x, 20 - tall, x, 20), fill=ink, width=max(1, int(k)))
    d.rectangle(self._at(k, x0, 24, x1, 27), fill=(186, 150, 96))
    d.rectangle(self._at(k, x0, 24, x0 + (x1 - x0) * share, 27), fill=(150, 130, 120) if off else (168, 52, 30))
    cx = x0 + (x1 - x0) * share
    red = (128, 112, 106) if off else (206, 30, 20)
    _glow(image, k, "rectangle", self._at(k, cx - 1, 0, cx + 6, 34), (60, 30, 0), 2, 90)
    d = ImageDraw.Draw(image)
    d.rectangle(self._at(k, cx - 1.3, -2, cx + 1.3, 34), fill=red)
    box = _box(self, k, cx - 8, 25, cx + 8, 36)
    _shadow(image, k, box, 4 * k, 3)
    _metal(image, k, box, 4 * k, (250, 214, 140, 96), (1.0, 0.82, 0.45), upright=False)    # brass grip
    _marks(self, ImageDraw.Draw(image), k, w)


def _console_cap(self, image, d, k, w, h, share):
    off = self.state != "normal"
    x0, x1, y = 16, w - 16, 17
    for i in range(21):
        x = x0 + (x1 - x0) * i / 20
        tall = 7 if i % 5 == 0 else 4
        d.line(self._at(k, x, y - 8 - tall, x, y - 8), fill=tuple(self.rack.skin["faint"]), width=max(1, int(k)))
    d.rounded_rectangle(self._at(k, x0 - 5, y - 2.5, x1 + 5, y + 2.5), 2.5 * k, fill=(0, 0, 0),
                        outline=(110, 112, 118), width=max(1, int(k)))
    _marks(self, d, k, w)
    cx = x0 + (x1 - x0) * share
    box = _box(self, k, cx - 15, y - 13, cx + 15, y + 15)
    _shadow(image, k, box, 4 * k, 6)
    colour = (110, 110, 114) if off else self.rack.skin["lit"]
    # a moulded cap in the lamp colour: two dished flanks and a white centre line
    _metal(image, k, box, 4 * k, (235, 150, 205, 245, 245, 205, 150, 235), tuple(c / 255 for c in colour))
    d = ImageDraw.Draw(image)
    d.rectangle(self._at(k, cx - 1.5, y - 11, cx + 1.5, y + 13), fill=(250, 250, 250))
    for dx in (-9, -6, 6, 9):
        d.line(self._at(k, cx + dx, y - 8, cx + dx, y + 10), fill=(0, 0, 0, 255), width=max(1, int(k)))


SLIDERS = {"Studio": _studio, "Chrome Knob": _chrome_knob, "LED Ladder": _led_ladder,
           "Neon Tube": _neon_tube, "Radio Dial": _radio_dial, "Console Cap": _console_cap}
DEFAULT_SLIDER = "Studio"


def register_slider(name, draw):
    """Add a design: draw(fader, image, d, k, w, h, share), share being 0 to 1."""
    SLIDERS[name] = draw


# ------------------------------------------------------------------ round knob
SWEEP = 270                     # degrees, from 7 o'clock round to 5 o'clock


class Knob(Control):
    """A round control. Drag up or right to raise it. Its design is the rack's
    `knob` (see KNOBS), unless `style` names one for this knob alone. Allow a
    square box of 60 units or more."""

    clickable = True

    def __init__(self, panel, variable, low=0.0, high=100.0, steps=100, command=None, style=None):
        super().__init__(panel)
        self.variable, self.low, self.high = variable, low, high
        self.steps, self.command, self.style = steps, command, style
        self._from = None
        variable.trace_add("write", lambda *_: self.draw())

    def render(self, image, d, k, w, h):
        off = self.state != "normal"
        share = min(1.0, max(0.0, (float(self.variable.get()) - self.low) / (self.high - self.low)))
        cx, cy, r = w / 2, h / 2, min(w, h) / 2
        lit = (120, 120, 124) if off else self.rack.skin["lit"]
        face = KNOBS.get(self.style or self.rack.knob, _chrome_face)
        scale = getattr(face, "scale", "ticks")
        faint, ink = tuple(self.rack.skin["faint"]), tuple(self.rack.skin["ink"])

        def at(turn, far):              # a point `far` from the centre, `turn` degrees from 12 o'clock
            return cx + np.sin(np.radians(turn)) * far, cy - np.cos(np.radians(turn)) * far

        # whatever is printed on the faceplate stays still
        if scale == "ticks":
            for i in range(21):
                turn = -SWEEP / 2 + SWEEP * i / 20
                on = i / 20 <= share + 1e-9 and share > 0
                d.line(self._at(k, *at(turn, r * 0.83), *at(turn, r)), fill=tuple(lit) if on else faint,
                       width=max(1, int(2 * k if on else k)))
        elif scale == "numbers":
            for i in range(11):
                self._words(d, k, *at(-SWEEP / 2 + SWEEP * i / 10, r * 0.87), str(i), r * 0.21, ink, "mm")
        elif scale == "dots":
            for i in range(11):
                x, y = at(-SWEEP / 2 + SWEEP * i / 10, r * 0.91)
                on = i == int(round(share * 10))
                size = r * (0.065 if on else 0.04)
                d.ellipse(self._at(k, x - size, y - size, x + size, y + size),
                          fill=tuple(lit) if on else faint)
        r *= {"ticks": 0.74, "numbers": 0.68, "dots": 0.76, "index": 0.90}[scale]
        box = _box(self, k, cx - r, cy - r, cx + r, cy + r)
        _shadow(image, k, box, r * k, 5)
        size = max(2, box[2] - box[0])
        art = face(size, lit)
        still, turning = art if isinstance(art, tuple) else (None, art)
        turning = turning.rotate(SWEEP / 2 - SWEEP * share, resample=Image.BICUBIC)    # anticlockwise is positive
        if still is not None:
            turning = Image.alpha_composite(still, turning)
        if off:
            turning = _dimmed(turning)
        image.alpha_composite(turning, box[:2])
        if scale == "index":            # the skirt turns under a fixed mark
            top = cy - r
            ImageDraw.Draw(image).polygon([self._at(k, cx - 4, top - 4), self._at(k, cx + 4, top - 4),
                                           self._at(k, cx, top + 3)], fill=tuple(lit), outline=(0, 0, 0))

    def press(self, event):
        if self.state == "normal":
            self._from = (event.x, event.y, float(self.variable.get()))

    def drag(self, event):
        if not self._from or self.state != "normal":
            return
        x, y, start = self._from
        moved = ((event.x - x) - (event.y - y)) / (self.rack.scale * 150)     # 150 units is the whole travel
        span = self.high - self.low
        share = round(min(1.0, max(0.0, (start - self.low) / span + moved)) * self.steps) / self.steps
        value = self.low + share * span
        if value != self.variable.get():
            self.variable.set(value)
            if self.command:
                self.command(value)

    def release(self, _event):
        self._from = None


def _dimmed(art):
    grey = art.convert("L").point(lambda v: v * 6 // 10)
    return Image.merge("RGBA", (grey, grey, grey, art.getchannel("A")))


def _chrome_face(size, lit):
    """The built-in knob, pointer at 12 o'clock."""
    yy, xx = (np.mgrid[0:size, 0:size] - (size - 1) / 2) / (size / 2)
    radius, angle = np.hypot(xx, yy), np.arctan2(yy, xx)
    face = 168 + 62 * np.cos(2 * (angle + 0.8)) + 20 * np.cos(4 * angle) + 7 * np.sin(radius * 70)
    v = np.where(radius > 0.8, 150 - 90 * (xx + yy) / 1.42, face)
    art = _picture(np.stack([v, v * 1.005, v * 1.03], axis=2)).convert("RGBA")
    art.putalpha(_mask(size, size, size // 2))
    ImageDraw.Draw(art).line((size / 2, size * 0.07, size / 2, size * 0.36), fill=tuple(lit) + (255,),
                             width=max(2, size // 14))
    return art


# ------------------------------------------------------------------ more knob designs
# face(size, lamp colour) returns one square RGBA picture that turns, or (still, turning):
# the still one holds the lighting, so highlights stay put as the knob turns. Pointers are
# drawn at 12 o'clock. face.scale says what is round it: "ticks", "numbers", "dots" or "index".
_AA = 3                         # drawn this many times larger, then reduced


class _Art:
    """A square to draw on, measured in fractions of the knob's radius from its centre."""

    def __init__(self, size):
        self.size, self.n = size, size * _AA
        self.image = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        yy, xx = (np.mgrid[0:self.n, 0:self.n] - (self.n - 1) / 2) / (self.n / 2)
        self.x, self.y = xx, yy
        self.r, self.a = np.hypot(xx, yy), np.arctan2(xx, -yy)     # a: clockwise from 12 o'clock

    def fill(self, colour, inside, light=1.0):
        """Paint `colour`, shaded by `light`, wherever `inside` is true."""
        rgb = np.asarray(colour, np.float32) * np.broadcast_to(light, self.r.shape)[..., None]
        rgba = np.dstack([np.clip(rgb, 0, 255), np.where(inside, 255, 0)])
        self.image.alpha_composite(Image.fromarray(rgba.astype(np.uint8), "RGBA"))

    def point(self, turn, far):
        half = self.n / 2
        return half + np.sin(np.radians(turn)) * far * half, half - np.cos(np.radians(turn)) * far * half

    def line(self, turn, near, far, width, colour):
        d, w = ImageDraw.Draw(self.image), max(1, int(width * self.n / 2))
        ends = [self.point(turn, near), self.point(turn, far)]
        d.line(ends, fill=colour, width=w)
        for x, y in ends:
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=colour)

    def dot(self, turn, far, radius, colour):
        x, y = self.point(turn, far)
        s = radius * self.n / 2
        ImageDraw.Draw(self.image).ellipse((x - s, y - s, x + s, y + s), fill=colour)

    def done(self):
        return self.image.resize((self.size, self.size), Image.LANCZOS)

    # lighting from the upper left, and the fanned highlights of turned metal
    def dome(self, strength=0.3):
        return 1 - strength * (self.x + self.y) / 1.42

    def turned(self, strength=0.3):
        return 1 + strength * np.cos(2 * (self.a - 0.8)) + 0.06 * np.sin(self.r * 120)


def _black_pointer(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((30, 30, 33), still.r <= 1.0, still.dome(0.55))
    still.fill((16, 16, 18), still.r <= 0.72)
    still.fill((52, 52, 56), still.r <= 0.57, still.turned(0.45))
    teeth = (turning.r > 0.57) & (turning.r <= 0.67)
    turning.fill((70, 70, 76), teeth & (np.sin(turning.a * 48) > 0.2))
    turning.line(0, 0.62, 0.95, 0.085, (226, 40, 34, 255))
    return still.done(), turning.done()


def _star_grip(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((26, 26, 29), still.r <= 1.0, still.dome(0.55))
    still.fill((46, 46, 50), still.r <= 0.46, still.turned(0.4))
    lobes = 0.74 + 0.085 * np.cos(turning.a * 7)
    star = (turning.r <= lobes) & (turning.r > 0.47)
    turning.fill((50, 50, 55), star, turning.dome(0.5))
    turning.fill((150, 150, 158), star & (turning.r > lobes - 0.035), turning.dome(0.8))
    turning.dot(0, 0.87, 0.085, (228, 38, 34, 255))
    return still.done(), turning.done()


def _gold_knurl(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((232, 220, 172), still.r <= 0.91, still.dome(0.12))
    still.fill((196, 178, 122), still.r <= 0.82, still.turned(0.32))
    edge = 1.0 - 0.035 * (np.sin(turning.a * 30) > 0.45)
    turning.fill((14, 13, 11), (turning.r <= edge) & (turning.r > 0.89))
    turning.line(0, 0.42, 0.72, 0.09, (24, 18, 8, 255))
    return still.done(), turning.done()


def _orange_bar(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((214, 78, 36), still.r <= 1.0, still.dome(0.22))
    still.fill((226, 88, 42), still.r <= 0.93, still.dome(0.14))
    bar = (np.abs(turning.x) <= 0.25) & (turning.r <= 0.96)
    across = np.clip(np.abs(turning.x) / 0.25, 0, 1)
    turning.fill((240, 108, 56), bar, 1.22 - 0.5 * across ** 2 - 0.12 * (turning.x > 0))
    turning.dot(0, 0.74, 0.08, (255, 240, 220, 255))
    return still.done(), turning.done()


def _top_hat(size, lit):
    red = (206, 22, 34)
    still, turning = _Art(size), _Art(size)
    still.fill(red, still.r <= 1.0, still.dome(0.3))
    turning.fill((0, 0, 0), (turning.r <= 0.66))
    flutes = 0.625 + 0.022 * np.sign(np.sin(turning.a * 36))
    turning.fill(red, turning.r <= flutes, 0.92 + 0.14 * np.sin(turning.a * 36))
    turning.fill(red, turning.r <= 0.52, turning.dome(0.35) * 1.08)
    try:
        font = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts",
                                               "bahnschrift.ttf"), max(6, int(turning.n * 0.105)))
    except OSError:
        font = ImageFont.load_default(turning.n * 0.105)
    for number in range(11):
        # placed so that each comes under the fixed mark at its own setting
        turn = SWEEP / 2 - SWEEP * number / 10
        label = Image.new("RGBA", (turning.n // 4, turning.n // 4), (0, 0, 0, 0))
        middle = label.width / 2
        ImageDraw.Draw(label).text((middle, middle), str(number), font=font, fill=(255, 248, 240), anchor="mm")
        x, y = turning.point(turn, 0.82)
        turning.image.alpha_composite(label.rotate(-turn, resample=Image.BICUBIC),
                                      (int(x - middle), int(y - middle)))
    return still.done(), turning.done()


def _colour_cap(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((34, 35, 39), still.r <= 1.0, still.dome(0.5))
    still.fill(tuple(lit), still.r <= 0.66, still.dome(0.28))
    flutes = (turning.r <= 0.97) & (turning.r > 0.74)
    turning.fill((66, 68, 74), flutes & (np.sin(turning.a * 26) > 0.35), turning.dome(0.5))
    turning.line(0, 0.04, 0.98, 0.16, (10, 10, 12, 255))
    turning.line(0, 0.08, 0.94, 0.05, (92, 94, 100, 255))
    return still.done(), turning.done()


def _white_dial(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((168, 166, 158), still.r <= 1.0, still.dome(0.4))
    still.fill((236, 233, 224), still.r <= 0.84, still.dome(0.2))
    teeth = (turning.r <= 0.99) & (turning.r > 0.86)
    turning.fill((110, 108, 102), teeth & (np.sin(turning.a * 34) > 0.55), turning.dome(0.3))
    turning.line(0, 0.28, 0.80, 0.10, (22, 22, 24, 255))
    return still.done(), turning.done()


_top_hat.scale = "index"
_white_dial.scale = "numbers"
_orange_bar.scale = "dots"
KNOBS = {"Chrome": _chrome_face, "Black Pointer": _black_pointer, "Star Grip": _star_grip,
         "Gold Knurl": _gold_knurl, "Orange Bar": _orange_bar, "Top Hat": _top_hat,
         "Colour Cap": _colour_cap, "White Dial": _white_dial}
DEFAULT_KNOB = "Chrome"

# ------------------------------------------------------------------ your own slider caps and knobs
SLIDER_PICTURES = os.path.join("controls", "sliders")       # inside a skins folder
KNOB_PICTURES = os.path.join("controls", "knobs")
_imported = set()


def _trimmed(path):
    with Image.open(path) as opened:
        art = opened.convert("RGBA")
    solid = art.getchannel("A").point(lambda v: 255 if v > 16 else 0).getbbox()
    if not solid:
        raise ValueError("the picture is completely transparent")
    return art.crop(solid)


def register_knob_picture(name, path):
    """A knob from a picture seen straight on, its pointer at 12 o'clock."""
    art = _trimmed(path)
    side = max(art.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(art, ((side - art.width) // 2, (side - art.height) // 2))
    KNOBS[name] = lambda size, lit: square.resize((size, size), Image.LANCZOS)
    _imported.add(("knob", name))


def register_slider_picture(name, path):
    """A slider whose cap is a picture, seen from above, running left to right."""
    art = _trimmed(path)

    def draw(self, image, d, k, w, h, share):
        x0, x1, y = 16, w - 16, 17
        for i in range(21):
            x = x0 + (x1 - x0) * i / 20
            tall = 7 if i % 5 == 0 else 4
            d.line(self._at(k, x, y - 8 - tall, x, y - 8), fill=tuple(self.rack.skin["faint"]),
                   width=max(1, int(k)))
        d.rounded_rectangle(self._at(k, x0 - 5, y - 2.5, x1 + 5, y + 2.5), 2.5 * k, fill=(0, 0, 0),
                            outline=(110, 112, 118), width=max(1, int(k)))
        if share > 0 and self.state == "normal":
            d.line(self._at(k, x0, y, x0 + (x1 - x0) * share, y), fill=tuple(self.rack.skin["lit"]),
                   width=max(1, int(2 * k)))
        _marks(self, d, k, w)
        scale = min(44 * k / art.width, 34 * k / art.height)
        cap = art.resize((max(1, int(art.width * scale)), max(1, int(art.height * scale))), Image.LANCZOS)
        if self.state != "normal":
            cap = _dimmed(cap)
        cx, cy = self._at(k, x0 + (x1 - x0) * share, y)
        left, top = int(cx - cap.width / 2), int(cy - cap.height / 2)
        shade = Image.new("L", image.size, 0)
        shade.paste(cap.getchannel("A"), (left, top + int(4 * k)))
        dark = Image.new("RGBA", image.size, (0, 0, 0, 0))
        dark.putalpha(shade.filter(ImageFilter.GaussianBlur(3 * k)).point(lambda v: v * 190 // 255))
        image.alpha_composite(dark)
        image.alpha_composite(cap, (left, top))

    SLIDERS[name] = draw
    _imported.add(("slider", name))


def is_imported(kind, name):
    """Whether a "slider" or "knob" design came from a picture."""
    return (kind, name) in _imported


def forget_picture(kind, name):
    if (kind, name) in _imported:
        _imported.discard((kind, name))
        (SLIDERS if kind == "slider" else KNOBS).pop(name, None)


def load_parts(folder):
    """Add the slider caps and knobs imported into a skins folder; the file's name
    is the design's name. Call it before the menus are made and the Rack is built."""
    for kind, sub, register, table in (("slider", SLIDER_PICTURES, register_slider_picture, SLIDERS),
                                       ("knob", KNOB_PICTURES, register_knob_picture, KNOBS)):
        where = os.path.join(folder, sub)
        if not os.path.isdir(where):
            continue
        for file in sorted(os.listdir(where)):
            name, ext = os.path.splitext(file)
            if ext.lower() != ".png" or (name in table and not is_imported(kind, name)):
                continue
            try:
                register(name, os.path.join(where, file))
            except (OSError, ValueError):
                continue


class Progress(Control):
    def __init__(self, panel):
        super().__init__(panel)
        self.value, self.active = 0.0, False

    def set(self, value):
        self.value = min(1.0, max(0.0, value))
        self.draw()

    def run(self, active):
        self.active, self.value = active, 0.0
        self.show(active)
        self.draw()

    def render(self, image, d, k, w, h):
        d.rounded_rectangle(self._at(k, 0, 0, w, h), h / 2 * k, fill=(8, 9, 10))
        if self.value > 0:
            d.rounded_rectangle(self._at(k, 0, 0, max(h, w * self.value), h), h / 2 * k, fill=self.rack.skin["lit"])


class Lamp(Control):
    """An indicator light with a name beside it."""

    def __init__(self, panel, text, colour):
        super().__init__(panel)
        self.text, self.colour = text, colour

    def render(self, image, d, k, w, h):
        cy = h / 2
        d.ellipse(self._at(k, 0, cy - 7, 14, cy + 7), fill=self.colour + (80,))
        d.ellipse(self._at(k, 3, cy - 4, 11, cy + 4), fill=self.colour, outline=(0, 0, 0))
        self._words(d, k, 19, cy, self.text, 11, self.rack.skin["faint"])


# ------------------------------------------------------------------ more controls


# ------------------------------------------------------------------ button designs
# design(button, image, k, w, h, tint, off, lit) draws the body and returns
# (lettering colour, how far the lettering moves down, whether a lamp dot is wanted).
# `lit` is None for an ordinary button, else whether this one of a set is chosen.
def _shaded(tint):
    return tuple(min(255, int(c * 1.22)) for c in tint), tuple(int(c * 0.72) for c in tint)


def _ink_on(colour):
    return (24, 22, 20) if colour[0] * 0.3 + colour[1] * 0.59 + colour[2] * 0.11 > 150 else (250, 248, 242)


def _studio_button(button, image, k, w, h, tint, off, lit):
    top, low, ink = (*_shaded(tint), (255, 255, 255)) if tint else ((88, 88, 92), (34, 34, 37), (236, 234, 226))
    if off:
        top, low, ink = (78, 79, 83), (50, 51, 54), (138, 139, 144)
    down = button._down
    if down:
        top, low = low, top
    shift = 1 if down else 0
    button._block(image, k, (0, shift, w, h + shift), 5, top, low, not down, not down)
    return ink, shift, lit is not None


def _pill_button(button, image, k, w, h, tint, off, lit):
    top, low, ink = (*_shaded(tint), (255, 255, 255)) if tint else ((102, 103, 110), (32, 33, 37), (240, 238, 232))
    if off:
        top, low, ink = (78, 79, 83), (48, 49, 52), (138, 139, 144)
    down = button._down
    if down:
        top, low = low, top
    shift = 1 if down else 0
    button._block(image, k, (0, shift, w, h + shift), h / 2, top, low, not down, not down)
    shine = Image.new("RGBA", image.size, (0, 0, 0, 0))       # light caught along the top
    ImageDraw.Draw(shine).rounded_rectangle(button._at(k, h * 0.3, 2 + shift, w - h * 0.3, h * 0.44 + shift),
                                            h * 0.21 * k, fill=(255, 255, 255, 18 if off else 46))
    image.alpha_composite(shine.filter(ImageFilter.GaussianBlur(k)))
    return ink, shift, lit is not None


def _chrome_button(button, image, k, w, h, tint, off, lit):
    shades = (252, 214, 168, 140, 232, 250, 150)
    if off:
        shades = (150, 132, 112, 100, 130, 140, 92)
    if button._down:
        shades = (140, 160, 185, 205, 215, 225, 170)
    colour = (1.0, 0.99, 0.965) if not tint else tuple(0.22 + 0.95 * c / 255 for c in tint)
    box = button._at(k, 0, 0, w, h)
    _shadow(image, k, tuple(int(v) for v in box), 6 * k, 3)
    _metal(image, k, box, 6 * k, shades, colour, upright=False)
    ink = (255, 255, 255) if tint else (52, 52, 56) if off else (34, 34, 38)
    return ink, 1 if button._down else 0, lit is not None


def _backlit_button(button, image, k, w, h, tint, off, lit):
    """A lens in a black bezel; the whole face lights instead of a lamp dot."""
    button._block(image, k, (0, 0, w, h), 6, (44, 44, 48), (12, 12, 14))
    glow = tint or (tuple(button.rack.skin["lit"]) if lit and not off else None)
    lens = glow or ((60, 61, 64) if off else (72, 73, 80))
    if button._down:
        lens = tuple(int(c * 0.75) for c in lens)
    if glow:
        _glow(image, k, "rectangle", tuple(int(v) for v in button._at(k, 2, 2, w - 2, h - 2)), glow, 4, 150)
    button._block(image, k, (3, 3, w - 3, h - 3), 4, tuple(min(255, int(c * 1.3)) for c in lens), lens,
                  True, False)
    ink = (136, 137, 142) if off else _ink_on(glow) if glow else (206, 204, 198)
    return ink, 1 if button._down else 0, False


def _keycap_button(button, image, k, w, h, tint, off, lit):
    """A keyboard key: a sloped skirt with a raised top that sinks when pressed."""
    top, low = _shaded(tint) if tint else ((236, 232, 220), (198, 194, 182))
    if off:
        top, low = (150, 150, 152), (122, 122, 126)
    drop = 3 if button._down else 0
    button._block(image, k, (0, 0, w, h + 1), 6, tuple(int(c * 0.66) for c in low),
                  tuple(int(c * 0.36) for c in low))
    button._block(image, k, (4, drop + 1, w - 4, h - 6 + drop), 4, top, low, True, False)
    ink = (255, 255, 255) if tint else (88, 88, 92) if off else (38, 36, 32)
    return ink, drop - 2, lit is not None


def _neon_button(button, image, k, w, h, tint, off, lit):
    """A black face with a glowing outline; a chosen one of a set glows brighter."""
    button._block(image, k, (0, 0, w, h), 7, (30, 30, 35), (10, 10, 13))
    colour = tint or tuple(button.rack.skin["lit"])
    strong = bool(tint or lit) or button._down
    if off or (lit is False and not button._down):
        colour = (96, 98, 106)
    edge = tuple(int(v) for v in button._at(k, 2, 2, w - 2, h - 2))
    if not off and lit is not False:
        layer = Image.new("RGBA", image.size, colour + (0,))
        mask = Image.new("L", image.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(edge, 6 * k, outline=255, width=int(4 * k))
        layer.putalpha(mask.filter(ImageFilter.GaussianBlur(2.5 * k)).point(
            lambda v: v if strong else v * 2 // 3))
        image.alpha_composite(layer)
    ImageDraw.Draw(image).rounded_rectangle(edge, 6 * k, outline=colour, width=max(1, int(1.6 * k)))
    ink = (112, 114, 122) if off or lit is False else tuple(c + (255 - c) * 2 // 3 for c in colour)
    return ink, 0, False


BUTTONS = {"Studio": _studio_button, "Pill": _pill_button, "Chrome": _chrome_button,
           "Backlit": _backlit_button, "Key Cap": _keycap_button, "Neon Rim": _neon_button}
DEFAULT_BUTTON = "Studio"


class InfoButton(Button):
    """A round blue button with a white, bold, lower-case i."""

    def render(self, image, d, k, w, h):
        cx, cy, r = w / 2, h / 2 + (1 if self._down else 0), min(w, h) / 2 - 1
        d.ellipse(self._at(k, cx - r, cy - r, cx + r, cy + r), fill=(46, 112, 224),
                  outline=(150, 190, 255), width=max(1, int(round(1.2 * k))))
        self._words(d, k, cx, cy, "i", 19, (255, 255, 255), "mm", "segoeuib.ttf")


class PictureTitle(Control):
    """A name or logo picture (PNG with transparency) that casts a soft shadow."""

    def __init__(self, panel, picture):
        super().__init__(panel)
        art = Image.open(picture).convert("RGBA")
        solid = art.getchannel("A").point(lambda v: 255 if v > 16 else 0)
        self.art = art.crop(solid.getbbox())

    def render(self, image, d, k, w, h):
        scale = min(w * k / self.art.width, h * k / self.art.height)
        art = self.art.resize((int(self.art.width * scale), int(self.art.height * scale)), Image.LANCZOS)
        x = int(self.pad * k)
        y = int((self.pad + h / 2) * k - art.height / 2)
        shade = Image.new("L", image.size, 0)
        shade.paste(art.getchannel("A"), (x + int(2 * k), y + int(3.5 * k)))
        shade = shade.filter(ImageFilter.GaussianBlur(2.2 * k)).point(lambda v: v * 200 // 255)
        shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        shadow.putalpha(shade)
        image.alpha_composite(shadow)
        image.alpha_composite(art, (x, y))


# ------------------------------------------------------------------ jog wheel
PHOTO = os.path.join(ART, "jog-wheel.png")


# Measured on the photograph (2240 x 448 pixels).
CROP = (40, 40, 2200, 410)          # the wheel without its empty margins
BAND = (47, 93, 2193, 357)          # the toothed part, which turns
CENTRE_X = 1115                     # middle of the one wide tooth
LEFT_TOOTH = (929, 1012)            # one tooth and gap, repeated to the left ...
WIDE_TOOTH = (1012, 1219)           # ... then the wide tooth, which shows the setting ...
RIGHT_TOOTH = (1219, 1302)          # ... then this one, repeated to the right
TEETH = 30                          # repeats each side: more than can ever be seen

PX_PER_DB = 16                      # screen pixels the wheel's face moves for 1 dB
SUPER = 4                           # columns worked out per screen column, to stop jagged edges


# Three shapes, each in two finishes: "Ribbed" is the photographed wheel,
# "Ridged" and "Knurled" are drawn.
JOG_WHEELS = ("Black Ribbed", "White Ridged", "White Ribbed", "Black Ridged",
              "Chrome Knurled", "Dark Knurled")
DEFAULT_JOG = JOG_WHEELS[0]


class JogWheel(tk.Canvas):
    """Drag it left or right and it turns under the mouse, calling `on_turn(dB)`
    as it goes. 0.05 dB per pixel; Shift is fine (0.01 dB), Ctrl is fast (0.2 dB).
    The mouse wheel over it turns 0.5 dB a click (0.1 dB with Shift). Where the
    wide tooth sits shows the setting: in the middle is 0 dB."""

    _DB_PER_PX = {"fine": 0.01, "normal": 0.05, "fast": 0.2}

    def __init__(self, parent, on_turn):
        super().__init__(parent, height=36, bg=jj.CARD, highlightthickness=0, bd=0,
                         cursor="sb_h_double_arrow")
        self._on_turn = on_turn
        self.style = DEFAULT_JOG
        self._shown = self._value = 0.0
        self._enabled = True
        self._hover = False
        self._last_x = None
        self._job = None
        self._size = None
        self._behind = None          # picture of the panel behind the wheel
        self.mark = jj.BLUE
        self._black = Image.open(PHOTO).convert("RGBA")
        self._white = None
        self._photo = self._black
        self._strip, self._middle = self._flatten()
        self.bind("<Configure>", self._resize)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Enter>", lambda _e: self._light(True))
        self.bind("<Leave>", lambda _e: self._light(False))

    # ---------------------------------------------------------- drawing
    def _whitened(self):
        """The photographed wheel in white: the same light and shade, lifted."""
        grey = np.asarray(self._black.convert("L"), np.float32) / 255.0
        lifted = np.clip(138 + 185 * grey ** 0.65, 0, 255)
        image = _picture(np.stack([lifted, lifted * 0.99, lifted * 0.965], axis=2)).convert("RGBA")
        image.putalpha(self._black.getchannel("A"))
        return image

    def _flatten(self):
        """The teeth as one flat strip, and where the middle of the wide tooth is in it."""
        rgb = np.asarray(self._photo.convert("RGB"))[BAND[1]:BAND[3]]
        left, wide, right = (rgb[:, a:b] for a, b in (LEFT_TOOTH, WIDE_TOOTH, RIGHT_TOOTH))
        wide = np.clip(wide * 1.45, 0, 255).astype(np.uint8)     # a touch lighter, to follow it
        strip = np.concatenate([left] * TEETH + [wide] + [right] * TEETH, axis=1)
        return strip, left.shape[1] * TEETH + CENTRE_X - WIDE_TOOTH[0]

    def _resize(self, event):
        """Fit the width given, and take whatever height keeps the wheel round."""
        width = event.width
        if width < 30:
            return
        scale = width / (CROP[2] - CROP[0])
        height = round((CROP[3] - CROP[1]) * scale)
        if int(self.cget("height")) != height:
            self.configure(height=height)
        if self._size == (width, height):
            return
        self._size = (width, height)
        if self.style == "White Ribbed" and self._white is None:
            self._white = self._whitened()
        photo = self._white if self.style == "White Ribbed" else self._black
        if photo is not self._photo:
            self._photo = photo
            self._strip, self._middle = self._flatten()
        self._wheel_only = self._photo.crop(CROP).resize((width, height), Image.LANCZOS)
        self._still = self._compose()
        box = (round((BAND[0] - CROP[0]) * scale), round((BAND[1] - CROP[1]) * scale),
               round((BAND[2] - CROP[0]) * scale), round((BAND[3] - CROP[1]) * scale))
        self._box = box
        self._mask = self._photo.getchannel("A").crop(BAND).resize(
            (box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
        # For each column on screen: which column of the flat strip is facing it, and how lit.
        radius = (BAND[2] - BAND[0]) / 2
        columns = (box[2] - box[0]) * SUPER
        across = np.clip((np.arange(columns) + 0.5) / columns * 2 - 1, -1, 1)
        theta = np.arcsin(across)
        self._arc = theta * radius
        self._shade = (0.42 + 0.58 * np.cos(theta) ** 0.7).astype(np.float32)[None, :, None]
        self._per_pixel = (BAND[2] - BAND[0]) / (box[2] - box[0])
        self._draw()

    def _compose(self):
        width, height = self._size
        if self._behind is None:
            still = Image.new("RGB", (width, height), jj.CARD)
        else:
            still = self._behind.resize((width, height))
        still.paste(self._wheel_only, (0, 0), self._wheel_only)
        return still

    def set_background(self, picture, mark):
        """The part of the panel the wheel covers, and the colour of the zero mark."""
        self._behind, self.mark = picture, mark
        if self._size:
            self._still = self._compose()
            self._draw()

    def set_style(self, name):
        self.style = name
        if self._size:                          # the other photograph may be needed
            width, self._size = self._size[0], None
            self._resize(types.SimpleNamespace(width=width))

    def _white_ridged(self):
        """A moulded thumb wheel with rounded ridges, in a matching surround,
        white or black."""
        dark = self.style == "Black Ridged"
        width, height = self._size
        aa = 3
        W, H = width * aa, height * aa
        behind = Image.new("RGB", self._size, jj.CARD) if self._behind is None else self._behind.resize(self._size)
        image = behind.convert("RGBA").resize((W, H), Image.BICUBIC)

        def capsule(box, fill):
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).rounded_rectangle(box, (box[3] - box[1]) / 2, fill=255)
            return mask, Image.new("RGBA", (W, H), fill)

        top = max(5, height // 7) * aa          # room for the zero mark
        mask, black = capsule((2 * aa, top + 2 * aa, W - 2 * aa, H), (0, 0, 0, 120))
        image.paste(black, (0, 0), mask.filter(ImageFilter.GaussianBlur(2 * aa)).point(lambda v: v // 2))
        # the surround: a pale ring, lit from above, with a sunken slot
        ramp = np.linspace(*((104, 34) if dark else (238, 150)), H)[:, None].repeat(W, axis=1)
        ring = _picture(np.stack([ramp, ramp, ramp * 0.98], axis=2)).convert("RGBA")
        mask, _ = capsule((aa, top - aa, W - aa, H - 2 * aa), (0, 0, 0, 0))
        image.paste(ring, (0, 0), mask)
        inner = (int(H * 0.16), top + int(H * 0.07), W - int(H * 0.16), H - int(H * 0.12))
        mask, slot = capsule(inner, (6, 6, 7, 255) if dark else (62, 62, 60, 255))
        image.paste(slot, (0, 0), mask)

        # the wheel: a barrel seen from the front, its ridges crowding towards the ends
        x0, x1 = int(H * 0.42), W - int(H * 0.42)
        y0, y1 = top - int(H * 0.02), H - int(H * 0.08)
        cols, rows = x1 - x0, y1 - y0
        across = (np.arange(cols) + 0.5) / cols * 2 - 1
        theta = np.arcsin(np.clip(across, -0.999, 0.999))
        radius = cols / 2
        pitch = cols / 17
        turned = self._shown * PX_PER_DB * aa
        along = (theta * radius - turned) / pitch + 0.5
        frac = along - np.floor(along)
        yy = ((np.arange(rows) + 0.5) / rows * 2 - 1)[:, None]
        ridge = 0.62 + 0.38 * np.sin(np.pi * frac) ** 0.6
        sheen = 1.0 - 0.34 * (yy + 0.28) ** 2 - 0.10 * yy
        light = ridge[None, :] * sheen * (0.55 + 0.45 * np.cos(theta)[None, :] ** 0.6)
        light *= 1.12 if self._hover and self._enabled else 1.0
        if dark:            # black needs a highlight along each ridge to show its shape
            shine = 62 * np.sin(np.pi * frac)[None, :] ** 3 * np.exp(-((yy + 0.35) / 0.42) ** 2) \
                * np.cos(theta)[None, :]
            wheel = np.clip(light[..., None] * np.array((60, 61, 66), np.float32) + shine[..., None], 0, 255)
        else:
            wheel = np.clip(light[..., None] * np.array((244, 242, 236), np.float32), 0, 255)
        # the ridge that shows the setting takes the mark's colour
        chosen = (np.floor(along) == 0)[None, :] & (np.abs(yy) < 0.66) & (np.abs(frac - 0.5)[None, :] < 0.2)
        if self._enabled:
            wheel[chosen] = np.array(Image.new("RGB", (1, 1), self.mark).getpixel((0, 0)), np.float32)
        # the barrel is a little taller in the middle than at its ends
        reach = 0.80 + 0.20 * np.cos(theta * 0.9)[None, :] - 0.05 * (1 - np.sin(np.pi * frac) ** 0.5)[None, :]
        solid = _picture(np.where(np.abs(yy) <= reach, 255, 0))
        image.paste(_picture(wheel).convert("RGBA"), (x0, y0), solid)
        return image.resize(self._size, Image.LANCZOS).convert("RGB")

    def _knurled(self):
        """A machined metal wheel with a diamond knurl between two polished lips,
        in chrome or dark metal."""
        dark = self.style == "Dark Knurled"
        width, height = self._size
        aa = 4
        W, H = width * aa, height * aa
        behind = Image.new("RGB", self._size, jj.CARD) if self._behind is None else self._behind.resize(self._size)
        image = behind.convert("RGBA").resize((W, H), Image.BICUBIC)

        top = max(5, height // 7) * aa          # room for the zero mark
        x0, x1 = 3 * aa, W - 3 * aa
        y0, y1 = top + aa, H - 3 * aa
        cols, rows = x1 - x0, y1 - y0
        shadow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(shadow).rounded_rectangle((x0, y0 + 3 * aa, x1, y1 + 2 * aa), 7 * aa, fill=150)
        image.paste((0, 0, 0, 255), (0, 0), shadow.filter(ImageFilter.GaussianBlur(2 * aa)))

        across = (np.arange(cols, dtype=np.float32) + 0.5) / cols * 2 - 1
        theta = np.arcsin(np.clip(across, -0.999, 0.999))
        down = np.arange(rows, dtype=np.float32)[:, None] + 0.5
        along = (theta * (cols / 2) - self._shown * PX_PER_DB * aa)[None, :]
        # polished metal mirrors the room: bright and dark bands round the curve
        room = np.interp(theta, (-1.57, -1.15, -0.55, -0.1, 0.45, 0.95, 1.3, 1.57),
                         (0.22, 0.66, 1.12, 0.84, 1.02, 0.52, 0.80, 0.20)).astype(np.float32)[None, :]

        lip = rows * 0.13
        pitch = (rows - 2 * lip) / 2.6          # one diamond, corner to corner
        u, v = (along + down) / pitch, (along - down) / pitch
        fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
        # each pyramid shows four faces, lit from the upper left
        face = np.where(np.abs(fu) > np.abs(fv), np.where(fu < 0, 1.34, 0.46), np.where(fv > 0, 1.02, 0.72))
        face = np.where(np.maximum(np.abs(fu), np.abs(fv)) > 0.44, 0.34, face)     # the cut between them
        light = face * room
        # the lips at the top and bottom edges are turned smooth
        for edge, levels in ((down, (0.80, 1.30, 0.90, 0.40)), (rows - down, (0.34, 0.95, 0.70, 0.34))):
            smooth = np.interp(edge, (0, lip * 0.35, lip * 0.75, lip), levels).astype(np.float32)
            light = np.where(edge < lip, smooth * room, light)
        if self._hover and self._enabled:
            light = light * 1.12
        metal = np.array((104, 106, 112) if dark else (214, 212, 208), np.float32)
        wheel = light[..., None] * metal + np.clip(light - 0.95, 0, None)[..., None] * (150 if dark else 120)
        # a smooth band across the knurl shows the setting, painted in the mark's colour
        here = (np.abs(along) < pitch * 0.34) & (down > lip * 1.3) & (down < rows - lip * 1.3)
        if self._enabled:
            colour = np.array(Image.new("RGB", (1, 1), self.mark).getpixel((0, 0)), np.float32)
            wheel = np.where(here[..., None], colour * (0.55 + 0.45 * room[..., None]), wheel)

        solid = Image.new("L", (cols, rows), 0)
        ImageDraw.Draw(solid).rounded_rectangle((0, 0, cols - 1, rows - 1), 7 * aa, fill=255)
        image.paste(_picture(np.clip(wheel, 0, 255)).convert("RGBA"), (x0, y0), solid)
        return image.resize(self._size, Image.LANCZOS).convert("RGB")

    def _show(self, image):
        """Dim if off, add the zero mark, and put the picture on the canvas."""
        if not self._enabled:
            image = Image.blend(image, Image.new("RGB", image.size, jj.CARD), 0.55)
        middle = image.width / 2 if self.style.endswith(("Ridged", "Knurled")) else \
            (CENTRE_X - CROP[0]) * self._size[0] / (CROP[2] - CROP[0])
        high = max(5, self._size[1] // 7)
        ImageDraw.Draw(image).polygon(
            [(middle - high * 0.8, 0), (middle + high * 0.8, 0), (middle, high)],
            fill=self.mark if self._enabled else jj.DISABLED)
        self._tk_image = ImageTk.PhotoImage(image, master=self)     # keep a reference
        self.delete("all")
        self.create_image(0, 0, anchor="nw", image=self._tk_image)

    def _draw(self):
        if not self._size:
            return
        if self.style.endswith("Knurled"):
            self._show(self._knurled())
            return
        if self.style.endswith("Ridged"):
            self._show(self._white_ridged())
            return
        turned = self._shown * PX_PER_DB * self._per_pixel
        index = np.clip((self._middle + self._arc - turned).astype(int), 0, self._strip.shape[1] - 1)
        light = 1.18 if self._hover and self._enabled else 1.0
        band = np.clip(self._strip[:, index] * (self._shade * light), 0, 255).astype(np.uint8)
        box = self._box
        image = self._still.copy()
        image.paste(Image.fromarray(band).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS),
                    box[:2], self._mask)
        self._show(image)

    def _light(self, hover):
        self._hover = hover
        self._draw()

    # ---------------------------------------------------------- turning
    def set_value(self, db):
        """Turn to show this setting; a big jump is turned through, not snapped."""
        self._value = db
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self._step(1 if abs(db - self._shown) <= 0.25 else 8)

    def _step(self, frames):
        self._shown += (self._value - self._shown) / frames
        self._draw()
        self._job = self.after(16, self._step, frames - 1) if frames > 1 else None

    def set_enabled(self, enabled):
        self._enabled = enabled
        self.configure(cursor="sb_h_double_arrow" if enabled else "arrow")
        self._draw()

    def _press(self, event):
        if self._enabled:
            self._last_x = event.x

    def _drag(self, event):
        if not self._enabled or self._last_x is None:
            return
        dx, self._last_x = event.x - self._last_x, event.x
        speed = "fine" if event.state & 0x0001 else "fast" if event.state & 0x0004 else "normal"
        if dx:
            self._on_turn(dx * self._DB_PER_PX[speed])

    def _release(self, _event):
        self._last_x = None

    def _wheel(self, event):
        if not self._enabled:
            return "break"
        step = 0.1 if event.state & 0x0001 else 0.5
        self._on_turn(step if event.delta > 0 else -step)
        return "break"              # don't scroll the settings column as well


def mount_wheel(panel, on_turn):
    """A JogWheel set into a panel, with the faceplate showing behind it.
    Returns (wheel, window); place the window from the panel's arrange()."""
    wheel = JogWheel(panel, on_turn)
    wheel.style = panel.rack.jog
    panel.rack.jog_wheels.append(wheel)
    window = Window(panel, wheel)

    def behind():
        if not window.width:
            return
        x, y = (int(v) for v in panel.coords(window.item))
        high = round(window.width * (CROP[3] - CROP[1]) / (CROP[2] - CROP[0]))
        wheel.set_background(panel.picture.crop((x, y, x + window.width, y + high)),
                             hexed(panel.rack.skin["lit"]))

    panel.after_paint.append(behind)
    return wheel, window


# ------------------------------------------------------------------ LED meter


def led_picture(colour, width, height, lit, pad):
    """One LED with a bevel lit from the upper left; a lit one glows round its edges.
    A lit one is shaded like coloured glass, in shades of its own colour, so the
    colour stays strong.
    The picture is `pad` pixels larger than the LED on every side, to hold the glow."""
    s = 4                                       # drawn large, then reduced
    size = ((width + 2 * pad) * s, (height + 2 * pad) * s)
    body = (pad * s, pad * s, (pad + width) * s - 1, (pad + height) * s - 1)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(body, min(3, height // 3) * s, fill=255)
    base = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    image = Image.new("RGBA", size, base + (0,))
    if lit:
        halo = mask.filter(ImageFilter.GaussianBlur(pad * s * 0.6))
        image.putalpha(halo.point(lambda v: v * 200 // 255))
    def shade_of(part, towards=None):
        """The colour scaled darker, or mixed `part` of the way towards another."""
        if towards is None:
            return tuple(min(255, int(c * part)) for c in base)
        return tuple(int(c + (t - c) * part) for c, t in zip(base, towards))

    # the face: the full colour, deepening a little towards the bottom
    shade = Image.linear_gradient("L").resize((size[0], height * s))
    face = Image.new("RGB", size, base)
    top = Image.new("RGB", (size[0], height * s), base if lit else shade_of(1.25))
    low = Image.new("RGB", (size[0], height * s), shade_of(0.80 if lit else 0.72))
    face.paste(Image.composite(low, top, shade), (0, pad * s))
    # the bevel: what the shape does not share with itself shifted down-right is lit,
    # and what it does not share shifted up-left is in shadow
    depth = max(1, min(3, height // 5)) * s
    bright = shade_of(0.42, (255, 255, 255)) if lit else (255, 255, 255)
    dark = shade_of(0.42) if lit else (0, 0, 0)
    for dx, ink, strength in ((depth, bright, 230 if lit else 110), (-depth, dark, 220 if lit else 170)):
        rim = ImageChops.subtract(mask, ImageChops.offset(mask, dx, dx))
        rim = rim.filter(ImageFilter.GaussianBlur(s * 0.7)).point(lambda v, a=strength: v * a // 255)
        face = Image.composite(Image.new("RGB", size, ink), face, rim)
    if lit:                                     # one small glint, so the rest keeps its colour
        spot = Image.new("L", size, 0)
        x, y = body[0] + width * s // 7, body[1] + height * s // 7
        ImageDraw.Draw(spot).ellipse((x, y, x + width * s // 4, y + max(2 * s, height * s // 4)), fill=200)
        face = Image.composite(Image.new("RGB", size, (255, 255, 255)), face,
                               spot.filter(ImageFilter.GaussianBlur(s * 0.9)))
    solid = face.convert("RGBA")
    solid.putalpha(mask)
    image.alpha_composite(solid)
    return image.resize((width + 2 * pad, height + 2 * pad), Image.LANCZOS)


class LedMeter(tk.Canvas):
    """Vertical two-channel LED meter, -42 to 0 dB. One LED per dB from -12 up,
    where the level matters most; one per 3 dB below that."""

    # the dB at the bottom of each LED, then the top of the scale
    EDGES = (*range(-42, -12, 3), *range(-12, 1))
    MARKS = (0, -3, -6, -9, -12, -18, -24, -30, -36, -42)

    def __init__(self, parent):
        super().__init__(parent, width=84, bg=SCREEN, highlightthickness=0)
        self.leds = [[], []]
        self.levels = [(-99.0, -99.0)] * 2
        self.bind("<Configure>", lambda _e: self._build())

    @staticmethod
    def _colours(top):
        if top > -3:
            return "#ff1a1a", "#3a1b22"
        if top > -12:
            return "#ffc400", "#3a3018"
        return "#00e05a", "#12332c"

    def _build(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        count = len(self.EDGES) - 1
        space = (height - 34) / count
        self.leds = [[], []]
        pictures = {}                   # each look is drawn once, then only swapped
        pad = 3
        for channel, x in enumerate((26, 54)):
            for i in range(count):
                bottom = int(round(height - 18 - i * space))
                top = int(round(height - 18 - (i + 1) * space)) + 2
                low, high = self.EDGES[i], self.EDGES[i + 1]
                pair = []
                for lit, colour in enumerate(self._colours(high)[::-1]):
                    key = (colour, max(2, bottom - top), lit)
                    if key not in pictures:
                        pictures[key] = ImageTk.PhotoImage(
                            led_picture(colour, 22, key[1], bool(lit), pad), master=self)
                    pair.append(pictures[key])
                item = self.create_image(x - pad, top - pad, anchor="nw", image=pair[0])
                self.leds[channel].append([item, low, high, pair, False])
            self.create_text(x + 11, height - 8, text="LR"[channel], fill=jj.TEXT, font=(jj.UI_FONT, 9, "bold"))
        self._pictures = pictures       # Tk forgets pictures that nothing else holds
        last = None
        for mark in self.MARKS:
            y = height - 18 - self.EDGES.index(mark) * space
            if last is not None and y - last < 11:      # no room in a short window
                continue
            last = y
            self.create_text(22, y, text=str(mark), anchor="e", fill=jj.MUTED, font=(jj.UI_FONT, 8))
        self.create_text(width / 2 + 9, 6, text="dB", fill=jj.MUTED, font=(jj.UI_FONT, 8))
        self._light()

    def show(self, levels):
        """levels: [(average dB, peak dB)] for left and right."""
        self.levels = levels
        self._light()

    def off(self):
        self.show([(-99.0, -99.0)] * 2)

    def _light(self):
        for channel, leds in enumerate(self.leds):
            average, peak = self.levels[channel]
            for led in leds:
                item, low, high, pair, shown = led
                lit = bool(average > low or low < peak <= high)
                if lit != shown:
                    led[4] = lit
                    self.itemconfigure(item, image=pair[lit])


class LedMeterH(LedMeter):
    """The same meter lying down: left channel above right, -42 to 0 dB from left
    to right. show() and off() work as for LedMeter. Allow a box of about 300 x 60
    units or more."""

    def __init__(self, parent):
        super().__init__(parent)
        self.configure(width=300, height=70)

    def _build(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        count = len(self.EDGES) - 1
        left, right, pad = 22, width - 14, 3
        space = (right - left) / count
        tall = max(4, min(22, (height - 18) // 2 - 4))
        self.leds = [[], []]
        if space < 4 or height < 30:
            return
        pictures = {}
        first = max(2, (height - 18 - 2 * tall - 6) // 2)
        for channel, y in enumerate((first, first + tall + 6)):
            for i in range(count):
                x = int(round(left + i * space))
                wide = max(2, int(round(left + (i + 1) * space)) - x - 2)
                low, high = self.EDGES[i], self.EDGES[i + 1]
                pair = []
                for lit, colour in enumerate(self._colours(high)[::-1]):
                    key = (colour, wide, lit)
                    if key not in pictures:
                        pictures[key] = ImageTk.PhotoImage(
                            led_picture(colour, wide, tall, bool(lit), pad), master=self)
                    pair.append(pictures[key])
                item = self.create_image(x - pad, y - pad, anchor="nw", image=pair[0])
                self.leds[channel].append([item, low, high, pair, False])
            self.create_text(10, y + tall / 2, text="LR"[channel], fill=jj.TEXT, font=(jj.UI_FONT, 9, "bold"))
        self._pictures = pictures       # Tk forgets pictures that nothing else holds
        below = first + 2 * tall + 14
        last = None
        for mark in reversed(self.MARKS):
            x = right if mark == 0 else left + self.EDGES.index(mark) * space
            if last is not None and x - last < 24:      # no room in a narrow window
                continue
            last = x
            self.create_text(x, below, text=str(mark), fill=jj.MUTED, font=(jj.UI_FONT, 8))
        self._light()


# ------------------------------------------------------------------ helpers


def inset(arrange, left=0, top=0, right=0, bottom=0):
    """Keep a panel's layout that much further in from its sides."""
    def arranged(panel, width, height):
        before = [control.box for control in panel.controls]
        faces, screens = arrange(panel, width - left - right, height - top - bottom)
        u = panel.rack.u
        for control, old in zip(panel.controls, before):
            if control.box is not None and control.box is not old:       # placed just now
                x, y, w, h = control.box
                control.box = (x + left, y + top, w, h)
        for item in panel.find_all():
            if panel.type(item) == "window":
                panel.move(item, u(left), u(top))

        def move(boxes):
            return [(x0 + left, y0 + top, x1 + left, y1 + top) for x0, y0, x1, y1 in boxes]

        return move(faces), move(screens)

    return arranged


def entry(panel, variable):
    """A text box for a panel; skin_entries() gives it the display colours."""
    return tk.Entry(panel, textvariable=variable, relief="flat", bd=4, highlightthickness=1,
                    highlightbackground="#000000", highlightcolor="#6b6b6b",
                    font=("Consolas", 10, "bold"))


def skin_entries(skin, *entries):
    """Call once at start and from rack.followers after a change of skin."""
    lcd, back = hexed(skin["lcd"]), hexed(skin["lcd_bg"])
    dim = hexed([c // 2 for c in skin["lcd"]])
    for box in entries:
        box.configure(fg=lcd, bg=back, insertbackground=lcd, disabledbackground=back,
                      disabledforeground=dim)


def add_skin_menu(bar, rack, variable, command=None):
    """The "Skin" menu on a jj.MenuBar. `command(name)` is where to save the choice."""
    menu = bar.add_menu("Skin", "s")

    def pick():
        rack.set_skin(variable.get())
        if command:
            command(variable.get())

    for name in SKINS:
        if not name.startswith("_"):
            menu.add_radiobutton(label=name, variable=variable, value=name, command=pick)
    return menu


# ------------------------------------------------------------------ demo
def add_slider_menu(bar, rack, variable, command=None):
    """The "Sliders" menu. `command(name)` is where to save the choice."""
    menu = bar.add_menu("Sliders", "l")

    def pick():
        rack.set_slider(variable.get())
        if command:
            command(variable.get())

    for name in SLIDERS:
        menu.add_radiobutton(label=name, variable=variable, value=name, command=pick)
    return menu


def demo_panels(parent, rack):
    """One of everything, filling `parent`: the demo window and Skin Design Studio's preview."""
    body = tk.Frame(parent, bg=SCREEN)
    body.pack(fill="both", expand=True)
    body.grid_columnconfigure(1, weight=1)
    body.grid_rowconfigure(0, weight=1)

    def nothing(panel, width, height):
        return [], []

    # ---- the column of controls
    left = Panel(body, rack, nothing, width=470, height=560)
    left.grid(row=0, column=0, rowspan=2, sticky="nsew")
    name = tk.StringVar(value="recording.wav")
    preset = tk.StringVar(value="Broadcast -18 dB")
    beside = tk.BooleanVar(value=True)
    quiet = tk.BooleanVar(value=True)
    mode = tk.StringVar(value="audio")
    strength = tk.DoubleVar(value=70)
    w = {}
    w["title"] = Label(left, "SKIN DESIGN STUDIO", 22)
    w["version"] = Display(left, "0.1", 11, "mm")
    w["lamp"] = Lamp(left, "Engine ready", (70, 220, 130))
    w["h1"] = Label(left, "INPUT FILE", 14)
    box = entry(left, name)
    w["file"] = Window(left, box)
    w["open"] = Button(left, "OPEN FILE")
    w["a"] = Dot(left, "Save beside the source file", beside, True)
    w["b"] = Dot(left, "Global output folder", beside, False)
    w["h2"] = Label(left, "SETTINGS", 14)
    w["l_preset"] = Label(left, "PRESETS", 11, faint=True)
    w["preset"] = Choice(left, preset, ["Broadcast -18 dB", "Podcast -16 dB", "No levelling"], size=12)
    w["l_strength"] = Label(left, "STRENGTH", 11, faint=True)
    w["value"] = Display(left, "70%", 12, "rm")
    w["fader"] = Fader(left, strength, marks=("0", "25", "50", "75", "100"),
                       command=lambda v: w["value"].configure(text=f"{v:.0f}%"))
    wheel, wheel_window = mount_wheel(left, lambda db: wheel_turn(db))
    w["trim"] = Display(left, "0 dB", 12, "rm")
    trim = [0.0]

    def wheel_turn(db):
        trim[0] = min(12.0, max(-12.0, trim[0] + db))
        wheel.set_value(trim[0])
        w["trim"].configure(text=f"{trim[0]:+.1f} dB")

    w["tick"] = Dot(left, "Turn down noise in pauses", quiet)
    w["knob"] = Knob(left, tk.DoubleVar(value=35))
    w["video"] = Button(left, "KEEP VIDEO", variable=mode, value="video", size=11)
    w["audio"] = Button(left, "AUDIO ONLY", variable=mode, value="audio", size=11)

    def arrange_left(panel, width, height):
        w["title"].place(30, 26, 240, 34)
        w["version"].place(352, 24, 80, 19)
        w["lamp"].place(342, 48, 100, 16)
        w["h1"].place(30, 104, 300, 20)
        w["file"].place(30, 132, 292, 27)
        w["open"].place(330, 132, 106, 27)
        w["a"].place(30, 166, 400, 22)
        w["b"].place(30, 190, 400, 22)
        w["h2"].place(30, 244, 300, 20)
        w["l_preset"].place(30, 274, 70, 28)
        w["preset"].place(104, 274, 332, 28)
        w["l_strength"].place(30, 314, 120, 20)
        w["value"].place(376, 312, 60, 23)
        w["fader"].place(30, 340, 406, 46)
        wheel_window.place(128, 410, 228, 39)
        w["trim"].place(366, 416, 70, 24)
        w["tick"].place(30, 466, 406, 22)
        w["knob"].place(38, 390, 72, 72)
        w["video"].place(90, 500, 160, 27)
        w["audio"].place(258, 500, 178, 27)
        return [(6, 8, 464, 80), (6, 92, 464, 222), (6, 232, 464, max(544, height - 6))], []

    left.arrange = arrange_left

    # ---- a screen and a meter
    top = Panel(body, rack, nothing, height=300)
    top.grid(row=0, column=1, sticky="nsew")
    head = Label(top, "PREVIEW", 15)
    scope = tk.Canvas(top, bg=SCREEN, highlightthickness=0, height=90)
    log_window = Window(top, scope)

    def trace(*_):
        scope.delete("all")
        wide, high = scope.winfo_width(), scope.winfo_height()
        x = np.arange(0, max(2, wide), 3)
        size = (0.25 + 0.6 * np.abs(np.sin(x / 61.0) * np.cos(x / 23.0))) * high / 2.4
        size *= 0.55 + 0.45 * np.abs(np.sin(x * 1.7))
        for at, half in zip(x, size):
            scope.create_line(int(at), high / 2 - half, int(at), high / 2 + half, fill=rack.skin["wave"][0],
                              width=2)

    scope.bind("<Configure>", trace)
    rack.followers.append(lambda _s: trace())
    meter = LedMeter(top)
    meter_window = Window(top, meter)
    level = LedMeterH(top)
    level_window = Window(top, level)

    def arrange_top(panel, width, height):
        card = getattr(rack, "preview_card", True)      # the Studio can take this card away
        head.show(card)
        log_window.show(card)
        if not card:
            level_window.show(False)
            meter_window.show(False)
            return [], []
        head.place(32, 22, 120, 30)
        upright, flat = "Upright" in rack.meters, "Horizontal" in rack.meters
        right = width - 118 if upright else width - 24
        bottom = height - 98 if flat else height - 16
        screens = [(24, 62, right, bottom)]
        log_window.place(30, 68, right - 36, bottom - 74)
        level_window.show(flat)
        meter_window.show(upright)
        if flat:
            screens.append((24, height - 88, right, height - 16))
            level_window.place(30, height - 83, right - 36, 62)
        if upright:
            screens.append((width - 108, 62, width - 20, height - 16))
            meter_window.place(width - 105, 70, 82, height - 94)
        return [(6, 8, width - 6, height - 6)], screens

    top.arrange = arrange_top
    meter.after(400, lambda: meter.show([(-8.0, -3.0), (-11.0, -6.0)]))
    level.after(400, lambda: level.show([(-8.0, -3.0), (-11.0, -6.0)]))

    # ---- the buttons and progress
    foot = Panel(body, rack, nothing, height=92)
    foot.grid(row=1, column=1, sticky="nsew")
    progress = Progress(foot)
    info = InfoButton(foot, "i")
    add = Button(foot, "+  ADD TO QUEUE", size=13)
    run = Button(foot, "RUN", tint=(46, 112, 224), size=13)
    stop = Button(foot, "ABORT", tint=(180, 34, 68), size=13)
    stop.state = "disabled"

    def finish():
        run.configure(state="normal")
        stop.configure(state="disabled")
        progress.run(False)

    def step(done=0):
        if stop.state == "disabled":
            return
        progress.set(done / 100)
        if done < 100:
            foot.after(40, step, done + 1)
        else:
            finish()

    def start():
        run.configure(state="disabled")
        stop.configure(state="normal")
        progress.run(True)
        step()

    run.command, stop.command = start, finish

    def arrange_foot(panel, width, height):
        if width >= 520:
            info.place(30, 22, 28, 28)
            add.place(width - 438, 17, 160, 36)
            run.place(width - 270, 17, 132, 36)
            stop.place(width - 130, 17, 100, 36)
        else:                       # a narrow window: closer together
            info.place(18, 22, 28, 28)
            add.place(width - 340, 17, 146, 36)
            run.place(width - 186, 17, 90, 36)
            stop.place(width - 88, 17, 70, 36)
        progress.place(30, 64, width - 60, 6)
        return [(6, 6, width - 6, height - 6)], []

    foot.arrange = arrange_foot
    progress.show(False)

    rack.followers.append(lambda s: skin_entries(s, box))
    skin_entries(rack.skin, box)
    return progress


def add_knob_menu(bar, rack, variable, command=None):
    """The "Knobs" menu. `command(name)` is where to save the choice."""
    menu = bar.add_menu("Knobs", "k")

    def pick():
        rack.set_knob(variable.get())
        if command:
            command(variable.get())

    for name in KNOBS:
        menu.add_radiobutton(label=name, variable=variable, value=name, command=pick)
    return menu


def add_button_menu(bar, rack, variable, command=None):
    """The "Buttons" menu. `command(name)` is where to save the choice."""
    menu = bar.add_menu("Buttons", "b")

    def pick():
        rack.set_button(variable.get())
        if command:
            command(variable.get())

    for name in BUTTONS:
        menu.add_radiobutton(label=name, variable=variable, value=name, command=pick)
    return menu


def add_jog_menu(bar, rack, variable, command=None):
    """The "Wheel" menu, for the jog wheel. `command(name)` is where to save the choice."""
    menu = bar.add_menu("Wheel", "w")

    def pick():
        rack.set_jog(variable.get())
        if command:
            command(variable.get())

    for name in JOG_WHEELS:
        menu.add_radiobutton(label=name, variable=variable, value=name, command=pick)
    return menu


# ------------------------------------------------------------------ saved designs
def rack_from_skin(window, path, scale):
    """A Rack set up as a design saved in Skin Design Studio: its skin, slider, knob,
    button, jog wheel and meters. `path` is the "[SDS-SKIN] name.json" file; its
    pictures and imported parts are looked for beside it."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    folder = os.path.dirname(os.path.abspath(path))
    load_skins(folder)
    load_parts(folder)
    if data["name"] not in SKINS:
        raise ValueError(f"the skin could not be loaded (is its picture there?): {path}")
    controls = data.get("controls", {})         # designs saved before Studio 0.24 have none
    rack = Rack(window, data["name"], scale, controls.get("slider"), controls.get("knob"),
                controls.get("wheel"), controls.get("button"))
    rack.meters = tuple(controls.get("meters", METERS))
    return rack


def build_demo():
    ctk.set_appearance_mode("dark")
    jj.apply_theme()
    app = ctk.CTk()
    app.title("Skin Design Studio")
    app.geometry("1100x640")
    app.minsize(1000, 600)

    load_skins(os.path.join(HERE, "skins"))
    load_parts(os.path.join(HERE, "skins"))
    skin = tk.StringVar(value=DEFAULT_SKIN)
    bar = jj.MenuBar(app)                       # packs itself along the top
    rack = Rack(app, skin.get(), ctk.ScalingTracker.get_widget_scaling(app))
    add_skin_menu(bar, rack, skin)
    slider = tk.StringVar(value=rack.slider)
    add_slider_menu(bar, rack, slider)
    add_knob_menu(bar, rack, tk.StringVar(value=rack.knob))
    add_jog_menu(bar, rack, tk.StringVar(value=rack.jog))
    add_button_menu(bar, rack, tk.StringVar(value=rack.button))
    progress = demo_panels(app, rack)
    app.rack, app.skin_var, app.slider_var, app.progress = rack, skin, slider, progress
    return app


if __name__ == "__main__":
    build_demo().mainloop()
