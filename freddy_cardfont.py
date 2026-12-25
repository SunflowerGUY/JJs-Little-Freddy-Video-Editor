"""
The lettering in the cards (Adrian, 23 December 2026, as in the Subtitle Toolbox): all of it 1 point
bigger and bold, in every look. install() is called once, after the skin and before anything is built.
A frame made in a card's colour is a card; anything made inside one gets the bigger font, whether it
gave one or not. The menus, tabs and header chips stay as they were.

Canvas lettering isn't a widget's font: use plus() for those.
"""

import customtkinter as ctk

_made = {}


class _CardFont(ctk.CTkFont):
    """Already made bigger: never made bigger twice (a segmented button hands its font on)."""


def plus(font):
    """A tuple font (family, size, ...) a point bigger and bold."""
    family, size, *rest = font
    return (family, size + 1, "bold", *(word for word in rest if word not in ("bold", "normal")))


def bigger(font=None):
    if isinstance(font, _CardFont):
        return font
    if isinstance(font, tuple):
        return plus(font)
    if font is None:
        font = ctk.CTkFont()
    key = (font.cget("family"), font.cget("size"), font.cget("slant"), font.cget("underline"))
    if key not in _made:
        _made[key] = _CardFont(family=key[0], size=key[1] + 1, weight="bold", slant=key[2], underline=key[3])
    return _made[key]


def in_card(widget):
    """True inside a card. A frame marked _is_card = False (the header chips) is not one."""
    while widget is not None:
        mark = getattr(widget, "_is_card", None)
        if mark is not None:
            return mark
        widget = getattr(widget, "master", None)
    return False


def _wrap(kind, menu=False):
    made, configure = kind.__init__, kind.configure

    def __init__(self, *args, **kwargs):
        inside = in_card(args[0] if args else kwargs.get("master"))
        if inside:
            kwargs["font"] = bigger(kwargs.get("font"))
            if menu:
                kwargs["dropdown_font"] = bigger(kwargs.get("dropdown_font"))
        self._card_text = inside
        made(self, *args, **kwargs)

    def _configure(self, *args, **kwargs):
        if kwargs.get("font") is not None and getattr(self, "_card_text", False):
            kwargs["font"] = bigger(kwargs["font"])
        return configure(self, *args, **kwargs)

    kind.__init__, kind.configure = __init__, _configure
    if kind.__dict__.get("config") is configure:    # the labels' other name for it
        kind.config = _configure


def install(card_colours, *labels):
    """card_colours: the fg_color a card is made with. labels: Freddy's own label classes."""
    colours = set(card_colours)
    made = ctk.CTkFrame.__init__

    def frame(self, *args, **kwargs):
        made(self, *args, **kwargs)
        colour = kwargs.get("fg_color")
        if isinstance(colour, str) and colour in colours:
            self._is_card = True

    ctk.CTkFrame.__init__ = frame
    for kind in (ctk.CTkLabel, ctk.CTkButton, ctk.CTkCheckBox, ctk.CTkRadioButton, ctk.CTkSwitch,
                 ctk.CTkEntry, ctk.CTkTextbox, ctk.CTkSegmentedButton, *labels):
        _wrap(kind)
    _wrap(ctk.CTkOptionMenu, menu=True)
    _wrap(ctk.CTkComboBox, menu=True)
