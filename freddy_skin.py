"""
Little Freddy on the shared JJ Skin Engine: any "[SDS-SKIN] name.json" file, drawn with the
objects of the skin library (see "skin engine", Freddy's own copy, and _JJ SKIN ENGINE\\README.md).

load(path) reads the file; install() swaps its textures, slider, buttons and jog wheel into
freddy_metal's sheets and widgets, so Navy and Gunmetal Blue are left as they were. Anything the
library doesn't have is replaced by the usual one and listed in MISSING.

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
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat, ImageTk

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
# first on the path: Freddy's folder still holds the older engine files that v4-4 uses
sys.path.insert(0, os.path.join(HERE, "skin engine", "engine"))

import freddy_metal as metal
import jj_skin_engine as library

core, rs = library.core, library.ctk_engine
BUNDLED = os.path.join(HERE, "skins", "[SDS-SKIN] light aluminmium.json")     # View > Skin: Light Aluminium
KEY = (61, 61, 65)          # an untinted button (the theme's CARD_2)
HOVERED = (85, 85, 91)      # and one the mouse is over (the theme's HOVER)


def read(path):
    """A design file's contents. Raises OSError, ValueError or KeyError if it is not one."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not (isinstance(data, dict) and isinstance(data.get("frame"), dict) and isinstance(data.get("face"), dict)):
        raise ValueError("this is not a skin file")
    library.read_skin(path)
    return data


def pictures(data):
    """The picture files a design needs beside it."""
    return [spec["file"] for spec in (data["frame"], data["face"])
            if library.family(spec.get("type")) == "Picture" and not os.path.isabs(spec.get("file", ""))]


def _brightness(rgb):
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255


def _mean(kind):
    return "#%02x%02x%02x" % tuple(int(v) for v in ImageStat.Stat(SKIN[kind](900, 600).convert("RGB")).mean)


def _rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def load(path):
    global FOLDER, SKIN, MISSING, INK, FAINT, MARK, LCD, LCD_BG, LIT, BG, FACE, RIM, LIGHT, SLIDER, BUTTON, WHEEL
    _name, SKIN, controls, missing = library.read_skin(path)    # raises library.SkinError
    FOLDER = os.path.dirname(os.path.abspath(path))
    # Freddy has no round knob, and keeps its own meter
    MISSING = [line for line in missing if not line.startswith(("knob", "meter"))]
    BG, FACE = _mean("frame"), _mean("face")
    if BG == FACE:                                  # Freddy tells them apart by their colour
        BG = "#%02x%02x" % tuple(max(0, v - 6) for v in _rgb(BG)[:2]) + BG[5:]
    LIGHT = {c for c in (BG, FACE) if _brightness(_rgb(c)) > 0.45}
    INK = core.hexed(SKIN["ink"]) if _brightness(SKIN["ink"]) < 0.4 else "#121316"
    FAINT = core.hexed(SKIN["faint"]) if _brightness(SKIN["faint"]) < 0.4 else "#2a2c32"
    MARK = SKIN["faint"]
    LCD, LCD_BG, LIT = (core.hexed(SKIN[k]) for k in ("lcd", "lcd_bg", "lit"))
    face = _rgb(FACE)
    RIM = "#%02x%02x%02x" % (tuple(int(v + (255 - v) * 0.7) for v in face) if FACE in LIGHT
                             else tuple(int(v + (255 - v) * 0.3) for v in face))
    SLIDER, BUTTON, WHEEL = controls["slider"], controls["button"], controls["wheel"]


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
    if isinstance(canvas, ctk.CTkCanvas) or getattr(canvas, "_keep_ink", False):     # CustomTkinter draws its round corners as lettering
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
        one = SKIN[kind](top.winfo_screenwidth() + 40, top.winfo_screenheight() + 40).convert("RGB")
        # A scrolling panel's cards run below the window: mirrored copies underneath, not black.
        tall = Image.new("RGB", (one.width, one.height * 3))
        for i in range(3):
            tall.paste(ImageOps.flip(one) if i % 2 else one, (0, one.height * i))
        cls._sheets[kind] = tall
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
    sheet = _sheet(metal.Metal, tk._default_root, "face")     # the one the cards use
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


def _picture_cap():
    """The picture behind an imported slider cap, or None for a drawn one."""
    if not rs.is_imported("slider", SLIDER):
        return None
    beside = os.path.join(FOLDER, rs.SLIDER_PICTURES, SLIDER + ".png")
    if os.path.isfile(beside):
        return beside
    folder = os.path.join(library.LIBRARY, "sliders", SLIDER)
    with open(os.path.join(folder, "object.json"), encoding="utf-8") as handle:
        return os.path.join(folder, json.load(handle)["picture"])


def _cap(h, off=False):
    """The cap of the design's slider, cut out of the engine's own drawing of it."""
    if (h, off) not in _caps and _picture_cap():
        art = rs._trimmed(_picture_cap())
        tall = max(18, min(30, h - 2))
        scale = min(44 / art.width, tall / art.height)
        art = art.resize((max(1, int(art.width * scale)), max(1, int(art.height * scale))), Image.LANCZOS)
        _caps[(h, off)] = ImageTk.PhotoImage(rs._dimmed(art) if off else art)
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


# ------------------------------------------------------------------ one background, no boxes
# Freddy lays out its window with plain frames. Painted in the background's average colour they
# showed as boxes and strips over the textured background, so each shows the texture behind it.
def _colour_of(widget):
    """The flat colour a layout frame is painted in, or None for anything else."""
    while widget is not None:
        if isinstance(widget, (ctk.CTkFrame, ctk.CTkTabview)):
            colour = widget.cget("fg_color")
            if colour != "transparent":
                return str(widget._apply_appearance_mode(colour)).lower()
        elif type(widget) is tk.Frame or isinstance(widget, ctk.CTkScrollableFrame):
            return str(tk.Frame.cget(widget, "bg")).lower()
        elif isinstance(widget, tk.Tk):
            return BG
        widget = widget.master
    return None


def _backdrop(frame, kind, colour):
    """Lay the texture under everything in a frame."""
    label = tk.Label(frame, bd=0, highlightthickness=0, bg=colour)
    label.place(x=0, y=0, relwidth=1, relheight=1)
    canvas = getattr(frame, "_canvas", None)
    if canvas is None:
        label.lower()
    else:
        tk.Misc.lower(label)
        tk.Misc.lift(label, canvas)             # over the frame's own flat paint, under the rest
    label.bindtags((str(frame),) + label.bindtags())

    def show(photo):
        label.configure(image=photo)
        label.image = photo

    frame._backdrop = label
    if isinstance(frame, ctk.CTkTabview):               # CustomTkinter refuses to bind its tab view
        frame.bind = types.MethodType(tk.Misc.bind, frame)
    metal.Metal.attach(frame, kind, show)


def _local(widget):
    """The background's colour where a widget sits, for the corners round a button or label."""
    sheet = metal.Metal.sheet(widget, "frame")
    top = widget.winfo_toplevel()
    x, y = widget.winfo_rootx() - top.winfo_rootx(), widget.winfo_rooty() - top.winfo_rooty()
    box = (max(0, x), max(0, y), max(1, x + widget.winfo_width()), max(1, y + widget.winfo_height()))
    colour = "#%02x%02x%02x" % tuple(int(v) for v in ImageStat.Stat(sheet.crop(box)).mean)
    if _brightness(_rgb(colour)) > 0.45:
        LIGHT.add(colour)                       # so lettering on it is printed dark
    return colour


def _blend(widget):
    if not widget.winfo_ismapped():
        return
    colour = _local(widget)
    if getattr(widget, "_blended", None) != colour:
        widget._blended = colour
        widget.configure(bg_color=colour)
        if isinstance(widget, ctk.CTkButton) and widget.cget("fg_color") == "transparent" and colour in LIGHT:
            _print_dark(widget, colour)


def _print_dark(button, colour):
    """A see-through button (the menu bar) on a pale background: dark lettering, and a pale
    shade for hovering and for the open menu in place of the dark one."""
    shade = "#%02x%02x%02x" % tuple(int(v * 0.86) for v in _rgb(colour))
    LIGHT.add(shade)
    words = button._apply_appearance_mode(button.cget("text_color"))
    if not hasattr(button, "_pale"):
        usual = button.configure

        def configure(*args, **kwargs):
            if str(kwargs.get("fg_color", "")).lower() == "#%02x%02x%02x" % KEY:
                kwargs["fg_color"] = button._pale
            usual(*args, **kwargs)

        button.configure = configure
    button._pale = shade
    button.configure(text_color=ink_on_face(words), hover_color=shade)


def _follow_scroll(inner, kind):
    """A scrolling panel: the texture stays still while the cards move over it, and fills the
    view below them."""
    canvas, bar = inner._parent_canvas, inner._scrollbar
    under = canvas.create_image(0, 0, anchor="nw")

    def paint():
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w > 2 and h > 2 and canvas.winfo_ismapped():
            sheet = metal.Metal.sheet(canvas, kind)
            top = canvas.winfo_toplevel()
            x, y = canvas.winfo_rootx() - top.winfo_rootx(), canvas.winfo_rooty() - top.winfo_rooty()
            canvas._under = ImageTk.PhotoImage(sheet.crop((x, y, x + w, y + h)), master=canvas)
            canvas.itemconfigure(under, image=canvas._under)
            canvas.coords(under, canvas.canvasx(0), canvas.canvasy(0))
            canvas.tag_lower(under)
        for widget in [inner, *_dressed(inner)]:
            if hasattr(widget, "_metal"):
                metal.Metal.queue(widget)

    told = str(canvas.cget("yscrollcommand"))       # the bar, or whoever shows and hides it

    def moved(first, last):
        if told:
            canvas.tk.call(*canvas.tk.splitlist(told), first, last)
        else:
            bar.set(first, last)
        canvas.after_idle(paint)

    canvas.configure(yscrollcommand=moved)
    canvas.bind("<Configure>", lambda _e: paint(), add="+")
    canvas.after_idle(paint)


def _under_canvas(canvas):
    """The workspace tabs draw themselves on a canvas: the texture goes under their drawing."""
    draw = canvas._draw

    def _draw(*args):
        draw(*args)
        if canvas.winfo_ismapped() and canvas.winfo_width() > 2:
            sheet = metal.Metal.sheet(canvas, "frame")
            top = canvas.winfo_toplevel()
            x, y = canvas.winfo_rootx() - top.winfo_rootx(), canvas.winfo_rooty() - top.winfo_rooty()
            canvas._under = ImageTk.PhotoImage(
                sheet.crop((x, y, x + canvas.winfo_width(), y + canvas.winfo_height())), master=canvas)
            canvas.tag_lower(canvas.create_image(0, 0, anchor="nw", image=canvas._under))

    canvas._draw = _draw
    canvas.bind("<Configure>", lambda _e: canvas._draw(), add="+")


def _dress(widget):
    for child in widget.winfo_children():
        if isinstance(child, tk.Toplevel) or child is getattr(widget, "_backdrop", None):
            continue
        try:
            is_frame = isinstance(child, (ctk.CTkFrame, ctk.CTkScrollableFrame, ctk.CTkTabview)) or type(child) is tk.Frame
            if is_frame and not hasattr(child, "_metal") and child.winfo_width() > 8 and child.winfo_height() > 8:
                colour = _colour_of(child)
                kind = "frame" if colour == BG else "face" if colour == FACE else None
                if kind:
                    if kind == "frame" and isinstance(child, (ctk.CTkFrame, ctk.CTkTabview)):
                        child.configure(border_width=0)     # the outlines of the invisible boxes
                    _backdrop(child, kind, colour)
                    if isinstance(child, ctk.CTkScrollableFrame):
                        _follow_scroll(child, kind)
            elif isinstance(child, ctk.CTkBaseClass) and not is_frame and _colour_of(widget) == BG:
                _blend(child)
            elif type(child).__name__ == "WorkspaceTabs" and not hasattr(child, "_under"):
                child._under = None
                _under_canvas(child)
                child._draw()
        except (tk.TclError, ValueError, AttributeError):
            pass
        if isinstance(child, ctk.CTkLabel) and SKIN.get("shadow", 0) > 0:
            child.after(60, _write_label, child)     # its card is dressed by now
        _dress(child)


def dress(app):
    """Called once the window is built; again, shortly, whenever something new appears."""
    job = [None]

    def run():
        job[0] = None
        _dress(app)
        for widget in list(metal.Metal._sheets and _dressed(app)):
            metal.Metal.queue(widget)

    def later(event=None):
        if job[0] is None:
            job[0] = app.after(120, run)

    app.bind_all("<Map>", later, add="+")
    app.bind("<Configure>", lambda e: e.widget is app and later(), add="+")
    later()


def _dressed(widget):
    for child in widget.winfo_children():
        if not isinstance(child, tk.Toplevel):
            if hasattr(child, "_backdrop"):
                yield child
            yield from _dressed(child)


def _shadow_words(canvas, x, y, ink, tags, behind=None, **words):
    """The shadow under lettering on a card, if the skin file sets a strength. Tk has no
    see-through colour, so the shadow is mixed with the colour it falls on."""
    try:
        if _on_face(canvas):                # the words themselves are printed like this
            ink = ink_on_face(ink)
        under = rs.lettering_shadow(tuple(v // 257 for v in canvas.winfo_rgb(ink)), SKIN.get("shadow", 0))
        if not under:
            return None
        rgb, alpha, drop = under
        behind = tuple(v // 257 for v in canvas.winfo_rgb(behind or FACE))
        mixed = "#%02x%02x%02x" % tuple((a * alpha + b * (255 - alpha)) // 255 for a, b in zip(rgb, behind))
        keep = getattr(canvas, "_keep_ink", False)
        canvas._keep_ink = True             # a pale shadow is not to be printed dark
        try:
            return canvas.create_text(x + round(drop), y + round(drop), fill=mixed, tags=tags, **words)
        finally:
            canvas._keep_ink = keep
    except (tk.TclError, ValueError):
        return None


def _hook_tick_shadows():
    """Tick boxes and switches write their words through the metal module."""
    plain = metal._dress_tick

    def _dress_tick(tick):
        plain(tick)
        words, label = getattr(tick, "_words", None), getattr(tick, "_text_label", None)
        if words is None or label is None:
            return
        try:
            words.delete("shade")           # its own tag: the metal module moves the words by theirs
            main = words.find_withtag("words")
            if main:
                x, y = words.coords(main[0])
                shade = _shadow_words(words, x, y, label.cget("fg"), "shade", anchor="w",
                                      text=label.cget("text"), font=label.cget("font"))
                if shade:
                    words.tag_lower(shade, main[0])
            if not getattr(words, "_follows", False):
                words._follows = True       # the shadow follows the words when the box is resized
                words.bind("<Configure>", lambda _e: words.after_idle(metal._dress_tick, tick), add="+")
        except tk.TclError:
            pass

    metal._dress_tick = _dress_tick


def _write_label(label):
    """A card label's words drawn again on a canvas over it, with the shadow under them."""
    try:
        inner = label._label
        words = getattr(label, "_shade", None)
        wanted = (SKIN.get("shadow", 0) > 0 and inner is not None and inner.cget("text")
                  and not str(inner.cget("image"))
                  and metal.Metal._card(label) is not None)
        if not wanted:
            if words is not None:
                words.place_forget()
            return
        if words is None:
            words = label._shade = tk.Canvas(label, bd=0, highlightthickness=0)
            words.bindtags((str(inner),) + words.bindtags())    # clicks and tooltips as before
            tk.Misc.bind(inner, "<Configure>", lambda _e: words.after_idle(_write_label, label), add="+")
        words.configure(bg=inner.cget("bg"))
        words.place(x=0, y=0, relwidth=1, relheight=1)
        font, text = inner.cget("font"), inner.cget("text")
        anchor, justify = str(inner.cget("anchor")), str(inner.cget("justify"))
        wrap = int(float(str(inner.cget("wraplength")) or 0))
        x0, y0, w, h = inner.winfo_x(), inner.winfo_y(), inner.winfo_width(), inner.winfo_height()
        side = "w" if anchor.startswith("w") else "e" if anchor.endswith("e") else "center"
        x = x0 if side == "w" else x0 + w if side == "e" else x0 + w / 2 - 1
        words.delete("words")
        how = dict(anchor=side, text=text, font=font, width=wrap, justify=justify)
        _shadow_words(words, x, y0 + h / 2, inner.cget("fg"), "words", behind=inner.cget("bg"), **how)
        words.create_text(x, y0 + h / 2, fill=inner.cget("fg"), tags="words", **how)
    except (tk.TclError, AttributeError, ValueError):
        pass


def _hook_label_shadows():
    draw, configure = ctk.CTkLabel._draw, ctk.CTkLabel.configure

    def _draw(self, *args, **kwargs):
        draw(self, *args, **kwargs)
        if SKIN.get("shadow", 0) > 0 and getattr(self, "_label", None) is not None:
            self.after(60, lambda: _write_label(self))

    def _configure(self, *args, **kwargs):
        configure(self, *args, **kwargs)
        if getattr(self, "_shade", None) is not None:
            self.after_idle(_write_label, self)

    ctk.CTkLabel._draw, ctk.CTkLabel.configure = _draw, _configure


def install():
    """Called after freddy_metal.install(), before anything is built."""
    _hook_text()
    _hook_labels()
    _hook_popups()
    _hook_keys()
    _hook_slots()
    _hook_tick_shadows()
    _hook_label_shadows()
    rs.jj.CARD = FACE                   # what the engine's wheel fades to when it is off
    metal.Metal.sheet = classmethod(_sheet)
    metal.slider_slot, metal.slider_cap, metal.key_image = _slot, _cap, _key
    metal.RIM_LIGHT, metal.BEHIND = _rgb(RIM), _rgb(BG)


try:
    load(BUNDLED)       # so the module is usable as soon as it is imported; Freddy may load another
except Exception:       # a lost or damaged built-in skin mustn't block the others; load() will say why
    pass
