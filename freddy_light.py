"""
Little Freddy's skins from Skin Design Studio: any saved "[SDS-SKIN] name.json" file.

load(path) reads the file; install() swaps its textures, slider, buttons and jog wheel into
freddy_metal's sheets and widgets, so Navy and Gunmetal Blue are left as they were. The textures
and controls are drawn by the Studio engine's own painters.

Screens stay dark. Lettering is printed dark only where it sits on a light surface (ink_on_face),
so a light design and a dark one can both be read.
"""

import colorsys
import json
import math
import os
import sys
import tkinter as tk
import types

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat, ImageTk

import freddy_metal as metal
import jj_rack_skins as core
import jj_rack_skins_ctk as rs

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
BUNDLED = os.path.join(HERE, "skins", "[SDS-SKIN] light aluminmium.json")     # View > Skin: Light Aluminium
KEY = (61, 61, 65)          # an untinted button (the theme's CARD_2)
HOVERED = (85, 85, 91)      # and one the mouse is over (the theme's HOVER)


def read(path):
    """A design file's contents and its skin. Raises OSError, ValueError or KeyError if it
    can't be used."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return data, core.skin_from_data(data, os.path.dirname(os.path.abspath(path)))


def _brightness(rgb):
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255


def _mean(kind):
    return "#%02x%02x%02x" % tuple(int(v) for v in ImageStat.Stat(SKIN[kind](900, 600).convert("RGB")).mean)


def _rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def load(path):
    global DESIGN, SKIN, INK, FAINT, MARK, LCD, LCD_BG, LIT, BG, FACE, RIM, LIGHT, SLIDER, BUTTON, WHEEL
    folder = os.path.dirname(os.path.abspath(path))
    DESIGN, SKIN = read(path)
    BG, FACE = _mean("frame"), _mean("face")
    if BG == FACE:                                  # Freddy tells them apart by their colour
        BG = "#%02x%02x%02x" % tuple(max(0, v - 6) for v in _rgb(BG)[:2]) + BG[5:]
    LIGHT = {c for c in (BG, FACE) if _brightness(_rgb(c)) > 0.45}
    INK = core.hexed(SKIN["ink"]) if _brightness(SKIN["ink"]) < 0.4 else "#121316"
    FAINT = core.hexed(SKIN["faint"]) if _brightness(SKIN["faint"]) < 0.4 else "#2a2c32"
    MARK = SKIN["faint"]
    LCD, LCD_BG, LIT = (core.hexed(SKIN[k]) for k in ("lcd", "lcd_bg", "lit"))
    face = _rgb(FACE)
    RIM = "#%02x%02x%02x" % (tuple(int(v + (255 - v) * 0.7) for v in face) if FACE in LIGHT
                             else tuple(int(v + (255 - v) * 0.3) for v in face))
    rs.load_parts(folder)
    controls = DESIGN.get("controls", {})
    SLIDER = controls.get("slider") if controls.get("slider") in rs.SLIDERS else rs.DEFAULT_SLIDER
    BUTTON = controls.get("button") if controls.get("button") in rs.BUTTONS else rs.DEFAULT_BUTTON
    WHEEL = controls.get("wheel") if controls.get("wheel") in rs.JOG_WHEELS else rs.DEFAULT_JOG


# ------------------------------------------------------------------ lettering on the faceplates
def ink_on_face(colour):
    """A light colour made for a dark screen, as it should be printed on light metal."""
    try:
        r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    except (TypeError, ValueError, IndexError):
        return colour
    bright = 0.299 * r + 0.587 * g + 0.114 * b
    if bright < 0.35:
        return colour
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.35:                                        # whites and greys
        return INK if bright > 0.82 else FAINT
    r, g, b = colorsys.hsv_to_rgb(h, 1.0, min(v, 0.30 / max(bright / v, 0.3)))
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def _on_face(canvas):
    if isinstance(canvas, ctk.CTkCanvas):     # CustomTkinter draws its round corners as lettering
        return False
    try:
        return str(canvas.cget("bg")).lower() in LIGHT
    except tk.TclError:
        return False


def _hook_text():
    """Words drawn on a canvas that is faceplate-coloured are printed dark."""
    create, change = tk.Canvas._create, tk.Canvas.itemconfigure

    def _create(self, kind, args, kw):
        if kind == "text" and _on_face(self):
            if args and isinstance(args[-1], dict):
                args = (*args[:-1], dict(args[-1]))
                if "fill" in args[-1]:
                    args[-1]["fill"] = ink_on_face(args[-1]["fill"])
            if "fill" in kw:
                kw = dict(kw, fill=ink_on_face(kw["fill"]))
        return create(self, kind, args, kw)

    def itemconfigure(self, item, cnf=None, **kw):
        if "fill" in kw and _on_face(self) and self.type(item) == "text":
            kw["fill"] = ink_on_face(kw["fill"])
        return change(self, item, cnf, **kw)

    tk.Canvas._create = _create
    tk.Canvas.itemconfigure = tk.Canvas.itemconfig = itemconfigure


def _hook_labels():
    """CustomTkinter's own lettering (labels, tick boxes, switches, radio buttons) is printed
    dark too where the widget is on a faceplate, and stays light on the blue and on buttons."""
    for kind in (ctk.CTkLabel, ctk.CTkCheckBox, ctk.CTkSwitch, ctk.CTkRadioButton):
        def _draw(self, *args, _plain=kind._draw, **kwargs):
            _plain(self, *args, **kwargs)
            label = getattr(self, "_label", None) or getattr(self, "_text_label", None)
            if label is not None and str(label.cget("bg")).lower() in LIGHT:
                label.configure(fg=ink_on_face(str(label.cget("fg"))))
        kind._draw = _draw


def _hook_popups():
    """Pop-up windows are flat colour: long wording is hard to read over the brushed grain."""
    attach = metal.Metal.attach.__func__

    def _attach(cls, widget, kind, show, inset=0, decorate=None):
        if not isinstance(widget.winfo_toplevel(), tk.Toplevel):
            attach(cls, widget, kind, show, inset, decorate)

    metal.Metal.attach = classmethod(_attach)


# ------------------------------------------------------------------ painters
def _sheet(cls, widget, kind):
    if kind not in cls._sheets:
        top = widget.winfo_toplevel()
        cls._sheets[kind] = SKIN[kind](top.winfo_screenwidth() + 40,
                                       top.winfo_screenheight() + 40).convert("RGB")
    return cls._sheets[kind]


_slots, _caps, _keys = {}, {}, {}


def _rack():
    return types.SimpleNamespace(skin=SKIN, button=BUTTON, font=None, scale=1.0)


def _drawer(**words):
    """Enough of an engine control for its painters to draw on."""
    thing = types.SimpleNamespace(pad=0, rack=_rack(), **words)
    for name in ("_at", "_block", "_words"):
        setattr(thing, name, types.MethodType(getattr(rs.Control, name), thing))
    return thing


def _face_piece(w, h, x=None, y=None):
    """A piece of the cards' sheet: the one at (x, y) in the window, else from its middle. (Making
    a texture at the size of a small control would squeeze a whole picture into it.)"""
    sheet = metal.Metal._sheets.get("face")
    if sheet is None:
        sheet = metal.Metal._sheets["face"] = SKIN["face"](2000, 1200).convert("RGB")
    if x is None:
        x, y = (sheet.width - w) // 2, (sheet.height - h) // 2
    x, y = max(0, min(x, sheet.width - w)), max(0, min(y, sheet.height - h))
    return sheet.crop((x, y, x + w, y + h))


def _groove(image):
    """A slider's groove and graduations, on a strip of the faceplate."""
    w, h = image.size
    d = ImageDraw.Draw(image)
    x0, x1, y = 12, w - 12, h // 2
    steps = max(8, (x1 - x0) // 14 // 5 * 5)
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i / steps
        tall = 5 if i % 5 == 0 else 3
        d.line((x, y + 8, x, y + 8 + tall), fill=MARK, width=1)
    d.rounded_rectangle((x0 - 6, y - 5, x1 + 6, y + 5), 5, fill=(6, 6, 7), outline=(120, 122, 128))
    return image


def _slot(w, h):
    if (w, h) not in _slots:
        _slots[(w, h)] = ImageTk.PhotoImage(_groove(_face_piece(w, h)))
    return _slots[(w, h)]


def _hook_slots():
    """Each slider's strip is cut from where the slider is, so the faceplate runs on through it."""
    draw = metal.MetalSlider._draw

    def _draw(self, no_color_updates=False):
        draw(self, no_color_updates)
        try:
            c, top = self._canvas, self.winfo_toplevel()
            w, h = int(c.winfo_width()), int(c.winfo_height())
            if w < 40 or h < 16 or not c.find_withtag("metal"):
                return
            place = (c.winfo_rootx() - top.winfo_rootx(), c.winfo_rooty() - top.winfo_rooty(), w, h)
            if getattr(self, "_place", None) != place:
                self._place = place
                self._strip = ImageTk.PhotoImage(_groove(_face_piece(w, h, *place[:2])), master=c)
            c.itemconfigure("metal", image=self._strip)
        except tk.TclError:
            pass

    metal.MetalSlider._draw = _draw


def _cap(h, off=False):
    """The cap of the design's slider, cut out of the engine's own drawing of it."""
    if (h, off) not in _caps:
        size = max(18, min(30, h - 2))
        k = 3 * size / 32
        fader = _drawer(state="disabled" if off else "normal", marks=(), ribs=rs.Fader.ribs)
        image = Image.new("RGBA", (int(120 * k), int(46 * k)), (0, 0, 0, 0))
        rs.SLIDERS[SLIDER](fader, image, ImageDraw.Draw(image), k, 120, 46, 0.5)
        half = {"Chrome Knob": 16, "Studio": 13}.get(SLIDER, 10)
        cut = image.crop((int((60 - half) * k), int(1 * k), int((60 + half) * k), int(33 * k)))
        mask = Image.new("L", cut.size, 0)
        shape = ImageDraw.Draw(mask)
        box = (0, 0, cut.width - 1, cut.height - 1)
        if SLIDER == "Chrome Knob":
            shape.ellipse(box, fill=255)
        else:
            shape.rounded_rectangle(box, 3 * k, fill=255)
        cut.putalpha(ImageChops.multiply(cut.getchannel("A"), mask))
        _caps[(h, off)] = ImageTk.PhotoImage(cut.resize((max(1, round(cut.width / 3)),
                                                          max(1, round(cut.height / 3))), Image.LANCZOS))
    return _caps[(h, off)]


def _key(w, h, colour, raised=True, dim=False, radius=5):
    """The design's button. Its middle, where the words are, is made one flat colour, so the
    box behind the lettering doesn't show."""
    k = 3 * h / 28
    button = _drawer(_down=not raised)
    image = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    tint = None if colour in (KEY, HOVERED) else colour
    ink = rs.BUTTONS[BUTTON](button, image, k, w * 3 / k, h * 3 / k, tint, dim, None)[0]
    image = image.resize((w, h), Image.LANCZOS)
    if colour == HOVERED:
        image = Image.merge("RGBA", [*(band.point(lambda v: min(255, int(v * 1.18))) for band in image.split()[:3]),
                                     image.getchannel("A")])
    x0, x1, y0, y1 = int(w * 0.06) + 2, w - int(w * 0.06) - 2, int(h * 0.18), h - int(h * 0.18)
    mid = tuple(int(v) for v in ImageStat.Stat(image.crop((x0, y0, x1, y1)).convert("RGB")).median)
    soft = Image.new("L", (w, h), 0)
    ImageDraw.Draw(soft).rectangle((x0, y0, x1, y1), fill=255)
    image.paste(Image.new("RGBA", (w, h), mid + (255,)), (0, 0), soft.filter(ImageFilter.GaussianBlur(1.5)))
    _keys[(w, h, colour, dim)] = ("#%02x%02x%02x" % mid, "#%02x%02x%02x" % tuple(ink[:3]))
    return image


def _hook_keys():
    """The lettering on a button takes the colour behind it and the design's ink."""
    paint = metal.MetalButton._paint_key

    def _paint_key(self):
        paint(self)
        try:
            c = self._canvas
            hover = getattr(self, "_hover_state", False) and self._hover
            colour = self._apply_appearance_mode(self._hover_color if hover else self._fg_color)
            dim = self.cget("state") == "disabled"
            found = _keys.get((int(c.winfo_width()), int(c.winfo_height()), _rgb(colour), dim))
            if found and self._text_label is not None:
                self._text_label.configure(bg=found[0])
                usual = ctk.ThemeManager.theme["CTkButton"]["text_color"]
                if not dim and self.cget("text_color") == usual:
                    self._text_label.configure(fg=found[1])
        except Exception:
            pass

    metal.MetalButton._paint_key = _paint_key


def paint_wheel(wheel, hover, mark, step):
    """Freddy's jog wheel drawn by the engine's, in the design's style."""
    w, h = wheel.winfo_width(), wheel.winfo_height()
    if w < 30 or h < 12:
        return
    helper = getattr(wheel, "_studio_wheel", None)
    if helper is None:
        helper = wheel._studio_wheel = rs.JogWheel(wheel, lambda *_: None)
        helper.style = WHEEL
    top = wheel.winfo_toplevel()
    behind = _face_piece(w, h, wheel.winfo_rootx() - top.winfo_rootx(), wheel.winfo_rooty() - top.winfo_rooty())
    helper._enabled, helper._hover, helper.mark = wheel._enabled, hover, mark
    helper._shown = wheel._angle / step * 14 / rs.PX_PER_DB
    if helper._size and helper._size[0] == w:
        helper.set_background(behind, mark)
    else:
        helper._behind = behind
        helper._resize(types.SimpleNamespace(width=w))
    wheel.delete("all")
    wheel.create_image(w / 2, h / 2, image=helper._tk_image)


def install():
    """Called after freddy_metal.install(), before anything is built."""
    _hook_text()
    _hook_labels()
    _hook_popups()
    _hook_keys()
    _hook_slots()
    rs.jj.CARD = FACE                   # what the engine's wheel fades to when it is off
    metal.Metal.sheet = classmethod(_sheet)
    metal.slider_slot, metal.slider_cap, metal.key_image = _slot, _cap, _key
    metal.RIM_LIGHT, metal.BEHIND = _rgb(RIM), _rgb(BG)


load(BUNDLED)       # so the module is usable as soon as it is imported; Freddy may load another
