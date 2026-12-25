"""
Little Freddy's Gunmetal Blue skin: the painters.

The texture, edge, screw and fader painters are borrowed from LEVELS MAGIC
(levels_rack_v0_4.py, the same Gunmetal Blue), so the two programs look alike.
Levels Magic draws every control as a picture on one canvas; Freddy keeps its ordinary
controls and puts the same pictures behind and on them:

  * one big sheet of brushed metal for the window and one for the cards; every card, Row and
    text label shows the part of the sheet that lies under it, so the grain runs on unbroken;
  * cards get Levels Magic's raised, lit edge and corner screws;
  * MetalSlider: a sunken, graduated plate with a ribbed metal cap and a red mark;
  * MetalButton: a shaded key with a lit top edge.

Freddy calls install() before it builds anything when the Gunmetal Blue skin is chosen.
"""

import numpy as np
import tkinter as tk
import weakref
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

_rng = np.random.default_rng(7)

# Levels Magic's Gunmetal Blue: (base colour, grain strength, sheen)
FRAME = ((23, 31, 45), 15, 0.28)    # the window: identical to Levels Magic's Gunmetal Blue frame
FACE = ((37, 49, 69), 13, 0.15)     # the cards: identical to Levels Magic's Gunmetal Blue face
# More blue in the metal (Adrian's mock-up, 22 Dec 2026, "saturation +42%"): each pixel's colour is
# pushed this far from its own grey, measured from the mock-up so the result matches it.
SATURATION, LIFT = 1.75, 1.4
RIBS = (150, 236, 250, 200, 150, 110, 70, 225, 70, 110, 160, 196, 214, 188, 132, 90)


# ------------------------------------------------------------------ painters (from Levels Magic)
def _picture(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def brushed(w, h, base, strength, sheen):
    def lines(step):
        few = _rng.random((h, w // step + 2)).astype(np.float32)
        return np.asarray(Image.fromarray(few).resize((w, h), Image.BILINEAR))

    grain = (lines(90) - 0.5) * strength + (lines(6) - 0.5) * strength * 0.8
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    light = 1 + sheen * np.cos((x - 0.33) * 7.0) - 0.10 * np.linspace(0, 1, h, dtype=np.float32)[:, None]
    metal = np.array(base, np.float32) * light[..., None]
    grey = (metal @ np.array((0.299, 0.587, 0.114), np.float32))[..., None]
    return _picture(grey + SATURATION * (metal - grey) + LIFT + grain[..., None])


def gloss(w, h, top, bottom, speckle=7):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    img = np.array(top, np.float32) + (np.array(bottom, np.float32) - np.array(top, np.float32)) * t
    img = np.repeat(img, w, axis=1) + (_rng.random((h, w)) - 0.5)[..., None] * speckle
    return _picture(img)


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


RIM_LIGHT, BEHIND = (112, 134, 176), (19, 33, 58)


def paint_card(image, scale=1.0):
    """The card's outline and its four screws, on `image` (the card's metal). One outline, the same
    on all four sides (Adrian, 22 Dec 2026: lit only at the top, it seemed to stop halfway down)."""
    w, h = image.size
    radius = max(5, round(7 * scale))
    outline = Image.new("RGB", (w, h), RIM_LIGHT)
    inner = Image.new("L", (w, h), 0)
    edge = max(2, round(2 * scale))
    inner.paste(_mask(w - 2 * edge, h - 2 * edge, radius - edge), (edge, edge))
    outline.paste(image, (0, 0), inner)
    image.paste(BEHIND, (0, 0, w, h))
    image.paste(outline, (0, 0), _mask(w, h, radius))
    turn = np.random.default_rng(3)
    inset, r = max(8, round(9 * scale)), max(3, round(4 * scale))
    for x in (inset, w - inset):
        for y in (inset, h - inset):
            _screw(image, x, y, r, turn.random() * np.pi)


def key_image(w, h, colour, raised=True, dim=False, radius=5):
    """A shaded key (Levels Magic's button): lit on top, darker below, with a lit top edge."""
    top = tuple(min(255, int(c * 1.22)) for c in colour)
    low = tuple(int(c * 0.72) for c in colour)
    if dim:
        top, low = tuple(int(c * 0.7) for c in top), tuple(int(c * 0.7) for c in low)
    if not raised:
        top, low = low, top
    body = gloss(w, h, top, low, 5).convert("RGBA")
    _edge(body, (0, 0, w, h), radius, raised, 1)
    body.putalpha(_mask(w, h, radius))
    return body


_slots = {}
_caps = {}


def slider_slot(w, h):
    """Levels Magic's fader plate: a sunken slot with graduations above and below a black groove."""
    key = (w, h)
    if key not in _slots:
        image = gloss(w, h, (14, 14, 16), (44, 44, 47), 4).convert("RGBA")
        _edge(image, (0, 0, w, h), 4, False, 1)
        d = ImageDraw.Draw(image)
        x0, x1, y = 12, w - 12, h // 2
        steps = max(8, (x1 - x0) // 14 // 5 * 5)
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i / steps
            long = i % 5 == 0
            tall = 5 if long else 3
            for side in (-1, 1):
                d.line((x, y + side * 5, x, y + side * (5 + tall)),
                       fill=(214, 208, 190) if long else (132, 128, 118), width=1)
        d.rounded_rectangle((x0 - 4, y - 2, x1 + 4, y + 2), 2, fill=(0, 0, 0))
        d.line((x0, y + 3, x1, y + 3), fill=(98, 98, 102), width=1)
        image.putalpha(_mask(w, h, 4))
        _slots[key] = ImageTk.PhotoImage(image)
    return _slots[key]


def slider_cap(h, off=False):
    """The ribbed metal cap with its red mark."""
    key = (h, off)
    if key not in _caps:
        cw, ch = 22, max(14, h - 2)
        column = np.interp(np.linspace(0, len(RIBS) - 1, cw), np.arange(len(RIBS)), RIBS)
        v = column[None, :] * np.linspace(1.08, 0.82, ch)[:, None] * (0.55 if off else 1.0)
        cap = _picture(np.stack([v, v * 0.985, v * 0.95], axis=2)).convert("RGBA")
        _edge(cap, (0, 0, cw, ch), 3, True, 1)
        ImageDraw.Draw(cap).line((cw // 2, 2, cw // 2, ch - 3), fill=(120, 110, 104) if off else (190, 30, 24), width=2)
        cap.putalpha(_mask(cw, ch, 3))
        _caps[key] = ImageTk.PhotoImage(cap)
    return _caps[key]


# ------------------------------------------------------------------ the sheets of metal
class Metal:
    """One sheet of metal for the window ("frame") and one for the cards ("face"). Anything given
    to attach() shows the part of its sheet that lies under it, cut again when it moves or resizes."""

    _sheets = {}
    _pending = set()
    _job = None
    _inside = weakref.WeakSet()     # pieces that lie on a card
    _sweep_job = None

    @classmethod
    def sheet(cls, widget, kind):
        if kind not in cls._sheets:
            top = widget.winfo_toplevel()
            w, h = top.winfo_screenwidth() + 40, top.winfo_screenheight() + 40
            cls._sheets[kind] = brushed(w, h, *(FRAME if kind == "frame" else FACE))
        return cls._sheets[kind]

    @classmethod
    def attach(cls, widget, kind, show, inset=0, decorate=None):
        """`show(photo)` receives the picture to display; `decorate(image)` may paint on it first."""
        widget._metal = [kind, show, inset, decorate, None]
        if kind == "face":
            if cls._sweep_job is None:      # anything moving may shift a piece on its card
                cls._sweep_job = 0
                tk.Misc.bind_all(widget, "<Configure>", lambda e: cls._moved(e), add="+")
        widget.bind("<Configure>", lambda _e, w=widget: cls.queue(w), add="+")
        # One built on a hidden tab gets no new size when the tab is shown, and stayed flat: cut it
        # as it appears (Adrian, 22 Dec 2026: a strip under "Add subtitles from a file").
        widget.bind("<Map>", lambda _e, w=widget: cls.queue(w), add="+")
        if kind == "face" and cls._card(widget) is not None:
            cls._inside.add(widget)
        cls.queue(widget)

    @classmethod
    def queue(cls, widget):
        cls._pending.add(widget)
        if cls._job is None:
            try:
                cls._job = widget.after(25, cls.flush)
            except Exception:
                cls._job = None

    @classmethod
    def _moved(cls, event):
        if cls._sweep_job:
            return

        def sweep():
            cls._sweep_job = 0
            for widget in list(cls._inside):
                cls.queue(widget)
        try:
            cls._sweep_job = event.widget.after(120, sweep)
        except (AttributeError, tk.TclError):
            cls._sweep_job = 0

    @staticmethod
    def _card(widget):
        """The outermost card the widget lies on, or None."""
        found, above = None, widget.master
        while above is not None:
            if getattr(above, "_metal", (None,))[0] == "face":
                found = above
            above = above.master
        return found

    @classmethod
    def flush(cls):
        cls._job = None
        # cards before what lies on them
        for widget in sorted(cls._pending, key=lambda w: str(w).count(".")):
            cls._pending.discard(widget)
            try:
                kind, show, inset, decorate, last = widget._metal
                w, h = widget.winfo_width() - 2 * inset, widget.winfo_height() - 2 * inset
                # even a sliver: an empty label 2 wide showed flat, as a short line (22 Dec 2026)
                if w < 1 or h < 1 or not widget.winfo_ismapped():
                    continue
                top = widget.winfo_toplevel()
                x = widget.winfo_rootx() - top.winfo_rootx() + inset
                y = widget.winfo_rooty() - top.winfo_rooty() + inset
                card = cls._card(widget) if kind == "face" else None
                if card is not None and card._metal[4]:
                    # cut from the card's own piece, wherever the card has moved since, or the
                    # two show as a box inside a box (Adrian, 22 Dec 2026)
                    cls._inside.add(widget)
                    x = card._metal[4][0] + widget.winfo_rootx() - card.winfo_rootx() + inset
                    y = card._metal[4][1] + widget.winfo_rooty() - card.winfo_rooty() + inset
                if last == (x, y, w, h):
                    continue
                sheet = cls.sheet(widget, kind)
                piece = sheet.crop((x, y, x + w, y + h))
                if decorate is not None:
                    decorate(piece)
                show(ImageTk.PhotoImage(piece, master=widget))
                widget._metal[4] = (x, y, w, h)
                widget._metal_piece = piece
                for follow in widget.__dict__.get("_metal_followers", ()):
                    follow()
                if kind == "face" and card is None:     # a card recut: so is what lies on it
                    for inner in list(cls._inside):
                        if str(inner).startswith(str(widget) + "."):
                            cls.queue(inner)
            except Exception:
                pass


# ------------------------------------------------------------------ tick boxes on a card
def _metal_behind(canvas):
    def show(photo):
        canvas.image_behind = photo
        canvas.delete("behind")
        canvas.create_image(0, 0, anchor="nw", image=photo, tags="behind")
        canvas.tag_lower("behind")
    Metal.attach(canvas, "face", show)


def _words_on_metal(label):
    """The label's words drawn again on a canvas over it, with the metal behind them."""
    words = tk.Canvas(label, bd=0, highlightthickness=0, bg=label.cget("bg"))
    words.bindtags((str(label),) + words.bindtags())    # clicks and hovering as before
    words.place(x=0, y=0, relwidth=1, relheight=1)
    _metal_behind(words)
    words.bind("<Configure>", lambda _e: words.coords("words", 1, words.winfo_height() / 2), add="+")
    return words


def _dress_tick(tick):
    try:
        if Metal._card(tick) is None:           # pop-ups and flat cards are left alone
            return
        if not hasattr(tick, "_words"):
            _metal_behind(tick._bg_canvas)
            _metal_behind(tick._canvas)
            tick._words = _words_on_metal(tick._text_label)
        words, label = tick._words, tick._text_label
        words.delete("words")
        words.create_text(1, max(1, words.winfo_height()) / 2, anchor="w", text=label.cget("text"),
                          font=label.cget("font"), fill=label.cget("fg"), tags="words")
    except (tk.TclError, AttributeError):
        pass


def _hook_ticks():
    for kind in (ctk.CTkCheckBox, ctk.CTkRadioButton, ctk.CTkSwitch):
        def _draw(self, *args, _plain=kind._draw, **kwargs):
            _plain(self, *args, **kwargs)
            if getattr(self, "_text_label", None) is not None:
                self.after(50, lambda: _dress_tick(self))
        kind._draw = _draw

        def configure(self, *args, _plain=kind.configure, **kwargs):
            _plain(self, *args, **kwargs)
            if "text" in kwargs and getattr(self, "_words", None) is not None:
                _dress_tick(self)           # new words don't redraw the box
        kind.configure = configure


# ------------------------------------------------------------------ icons on a card
def clear_icon(button, art, size=20, ring_on=True):
    """A round icon button that shows the card's metal round its picture, not a flat box
    (Adrian, 22 Dec 2026). The piece of the card under it is painted with the icon on top.
    Where there is no metal card (pop-ups), the button is left as it is."""
    face = tk.Label(button, bd=0, highlightthickness=0)
    face.bindtags((str(button._canvas),) + face.bindtags())     # clicks and tooltips as before
    state = {"over": False, "card": None}

    def paint():
        try:
            card = state["card"]
            if card is None:
                card = button.master
                while card is not None and not hasattr(card, "_metal"):
                    card = card.master
                if card is None:
                    return
                state["card"] = card
                card.__dict__.setdefault("_metal_followers", []).append(paint)
            whole = getattr(card, "_metal_piece", None)
            w, h = button.winfo_width(), button.winfo_height()
            if whole is None or w < 8 or h < 8:
                return
            x, y = button.winfo_rootx() - card.winfo_rootx(), button.winfo_rooty() - card.winfo_rooty()
            piece = whole.crop((x, y, x + w, y + h)).convert("RGBA")
            side = max(8, round(size * button._get_widget_scaling()))
            if state["over"] and ring_on:                       # a soft ring while the mouse is on it
                ring = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
                r = (side / 2 + 3) * 4
                ImageDraw.Draw(ring).ellipse((w * 2 - r, h * 2 - r, w * 2 + r, h * 2 + r), fill=(255, 255, 255, 110))
                piece.alpha_composite(ring.resize((w, h), Image.LANCZOS))
            icon = art.convert("RGBA").resize((side, side), Image.LANCZOS)
            piece.alpha_composite(icon, ((w - side) // 2, (h - side) // 2))
            face.image = ImageTk.PhotoImage(piece, master=face)
            face.configure(image=face.image)
            face.place(x=0, y=0, relwidth=1, relheight=1)
            face.lift()
        except (tk.TclError, ValueError):
            pass

    def over(value):
        state["over"] = value
        paint()

    face.bind("<Enter>", lambda _e: over(True), add="+")
    face.bind("<Leave>", lambda _e: over(False), add="+")
    for event in ("<Configure>", "<Map>"):
        button._canvas.bind(event, lambda _e: button.after(60, paint), add="+")


# ------------------------------------------------------------------ widgets
class MetalSlider(ctk.CTkSlider):
    """CustomTkinter's slider with Levels Magic's fader drawn over it, so everything Freddy does to
    a slider (its range, steps, gradient tracks...) goes on working."""

    def __init__(self, master, **kwargs):
        height = max(int(kwargs.get("height", 16)), 28)
        kwargs.update(height=height, border_width=(height - 4) // 2, button_corner_radius=3, button_length=12)
        super().__init__(master, **kwargs)
        self._metal_size = None
        self._canvas.bind("<Configure>", lambda _e: self.after_idle(self._metal_check), add="+")
        self._canvas.bind("<Map>", lambda _e: self.after_idle(self._metal_check), add="+")

    def _metal_check(self):
        """The fader is drawn once the slider has its real size (it is first made unshown)."""
        try:
            c = self._canvas
            if self._metal_size != (c.winfo_width(), c.winfo_height()) or not c.find_withtag("metal"):
                self._draw()
        except tk.TclError:
            pass

    def _hide_handle(self):
        """CustomTkinter's own handle stays unseen under the cap."""
        for item in self._canvas.find_withtag("slider_parts"):
            for option in ("fill", "outline"):
                try:
                    self._canvas.itemconfigure(item, **{option: ""})
                except tk.TclError:
                    pass

    # CustomTkinter paints its handle again as the mouse comes and goes, even on a disabled
    # slider, which is not redrawn: a pale square showed round the cap (Adrian, 22 Dec 2026).
    def _on_enter(self, event=0):
        super()._on_enter(event)
        if self._canvas.find_withtag("cap"):
            self._hide_handle()

    def _on_leave(self, event=0):
        super()._on_leave(event)
        if self._canvas.find_withtag("cap"):
            self._hide_handle()

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        c = self._canvas
        w, h = int(c.winfo_width()), int(c.winfo_height())
        if w < 40 or h < 16:
            return
        self._metal_size = (w, h)
        c.delete("metal")
        c.delete("cap")
        c.create_image(0, 0, anchor="nw", image=slider_slot(w, h), tags="metal")
        c.tag_lower("metal")
        if c.find_withtag("border_parts"):
            c.tag_raise("metal", "border_parts")  # above the slider's own backing, below its track
        box = c.bbox("slider_parts")
        if box:
            off = self.cget("state") == "disabled"
            self._hide_handle()
            c.create_image((box[0] + box[2]) / 2, h / 2, image=slider_cap(h, off), tags="cap")
            c.tag_raise("cap")


class MetalButton(ctk.CTkButton):
    """A CTkButton drawn as one of Levels Magic's shaded keys."""

    def _draw(self, no_color_updates=False):
        super()._draw(no_color_updates)
        self._paint_key()

    def _on_enter(self, event=None):
        super()._on_enter(event)
        self._paint_key()

    def _on_leave(self, event=None):
        super()._on_leave(event)
        self._paint_key()

    def _paint_key(self):
        try:
            c = self._canvas
            fg = self._fg_color
            if fg == "transparent":
                return
            hover = getattr(self, "_hover_state", False) and self._hover
            colour = self._hover_color if hover else fg
            colour = self._apply_appearance_mode(colour)
            w, h = int(c.winfo_width()), int(c.winfo_height())
            if w < 8 or h < 8 or not isinstance(colour, str) or not colour.startswith("#"):
                return
            rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
            dim = self.cget("state") == "disabled"
            key = (w, h, rgb, dim)
            cache = self.__dict__.setdefault("_key_cache", {})
            if key not in cache:
                cache.clear()
                cache[key] = ImageTk.PhotoImage(key_image(w, h, rgb, True, dim), master=c)
            c.delete("metalkey")
            c.create_image(0, 0, anchor="nw", image=cache[key], tags="metalkey")
            c.tag_raise("metalkey")
            mid = tuple(int((a + b) / 2) for a, b in zip(tuple(min(255, int(v * 1.22)) for v in rgb),
                                                         tuple(int(v * 0.72) for v in rgb)))
            self._text_label.configure(bg="#%02x%02x%02x" % mid)
        except Exception:
            pass


def install():
    """Use the metal sliders and keys for every slider and button made from here on."""
    ctk.CTkSlider = MetalSlider
    ctk.CTkButton = MetalButton
    _hook_ticks()
