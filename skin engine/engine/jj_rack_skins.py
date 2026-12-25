"""
Skin Design Studio - the skins themselves: colours and textures, no GUI toolkit.

Taken unchanged from LEVELS MAGIC 0.55.W. Needs numpy and Pillow only, so a
CustomTkinter, PySide6 or web app can all draw from the same source.

    py jj_rack_skins.py export FOLDER     writes skins.json and every texture as PNG
"""

import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image, ImageOps, ImageEnhance

SCREEN = "#0a0b0c"          # inside every screen: waveforms, meter, queue, log
SS = 2                      # controls are drawn this many times larger, then reduced


# ------------------------------------------------------------------ textures
_rng = np.random.default_rng(7)


def _picture(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _noise(w, h, cx, cy):
    small = _rng.random((max(2, h // cy), max(2, w // cx))).astype(np.float32)
    return np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC))


def wood(w, h, dark=(44, 21, 10), light=(138, 78, 38), depth=1.0):
    y = np.arange(h, dtype=np.float32)[:, None]
    warp = _noise(w, h, 420, 90) * 90 + _noise(w, h, 130, 40) * 22
    rings = (np.sin((y + warp) / 7.5) * 0.5 + 0.5) ** 3
    t = 0.45 * rings + 0.35 * _noise(w, h, 60, 2) + 0.2 * _noise(w, h, 500, 120)
    dark, light = np.array(dark, np.float32), np.array(light, np.float32)
    img = dark + (light - dark) * t[..., None]
    img *= (0.88 + 0.24 * _noise(w, h, 9, 2))[..., None]
    return _picture(img * depth)


def brushed(w, h, base, strength, sheen, hue=0.0, tint=0.0):
    """Brushed metal. `tint` (0 to 1) colours it like anodised metal, in the `hue`
    (0 to 360 degrees round the colour wheel)."""
    def lines(step):
        few = _rng.random((h, w // step + 2)).astype(np.float32)
        return np.asarray(Image.fromarray(few).resize((w, h), Image.BILINEAR))

    grain = (lines(90) - 0.5) * strength + (lines(6) - 0.5) * strength * 0.8
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    light = 1 + sheen * np.cos((x - 0.33) * 7.0) - 0.10 * np.linspace(0, 1, h, dtype=np.float32)[:, None]
    metal = np.array(base, np.float32) * light[..., None] + grain[..., None]
    if tint:
        colour = np.array(colorsys.hsv_to_rgb(hue / 360.0, 1.0, 1.0), np.float32)
        metal = metal * (1 - tint * (1 - colour))
    return _picture(metal)


def saturate(image, amount):
    """Make the colour in a texture richer (above 1) or greyer (below 1, 0 is grey)."""
    return image if amount == 1 else ImageEnhance.Color(image.convert("RGB")).enhance(amount)


def gloss(w, h, top, bottom, speckle=7):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    img = np.array(top, np.float32) + (np.array(bottom, np.float32) - np.array(top, np.float32)) * t
    img = np.repeat(img, w, axis=1) + (_rng.random((h, w)) - 0.5)[..., None] * speckle
    return _picture(img)


def red_metal(w, h, depth=1.0, colour=None):
    """Polished red metal: fine upright grain, soft bands of light across it."""
    # The bands are placed on the screen rather than on the (larger) picture, so
    # they fall where they can be seen.
    across = np.arange(w, dtype=np.float32) / max(1, w - 200)
    down = np.arange(h, dtype=np.float32) / max(1, h - 400)
    level = np.interp(down, (0, 0.14, 0.26, 0.375, 0.50, 0.66, 0.75, 0.84, 0.93, 1.0),
                      (100, 158, 168, 232, 172, 112, 112, 156, 126, 116))[:, None]
    red = np.repeat(level.astype(np.float32), w, axis=1)
    red *= 1 + 0.07 * np.cos((across - 0.42) * 4.5)[None, :]

    def glint(cx, cy, sx, sy):
        return (np.exp(-((across - cx) / sx) ** 2)[None, :] * np.exp(-((down - cy) / sy) ** 2)[:, None]).astype(np.float32)

    white = glint(0.95, 0.375, 0.24, 0.055) * 0.55 + glint(0.02, 0.83, 0.13, 0.022) * 0.5
    white += glint(0.40, 0.13, 0.20, 0.014) * 0.16

    def lines(step):
        few = _rng.random((h // step + 2, w)).astype(np.float32)
        return np.asarray(Image.fromarray(few).resize((w, h), Image.BILINEAR))

    grain = 1 + (lines(110) - 0.5) * 0.17 + (lines(9) - 0.5) * 0.09
    part = (1.0, 0.012, 0.012) if colour is None else tuple(c / max(1, max(colour)) for c in colour)
    img = np.stack([red * part[0], red * part[1], red * part[2]], axis=2) * grain[..., None]
    glare = (255, 200, 200) if colour is None else tuple(200 + 55 * p for p in part)
    img += (np.array(glare, np.float32) - img) * white[..., None]
    return _picture(img * depth)


def carbon(w, h, depth=1.0, shine=1.0, tint=(1.0, 1.01, 1.06)):
    """Lacquered black carbon fibre: a 2 x 2 twill weave under a gloss coat."""
    tow = 4                                     # pixels across one bundle of fibres
    # one repeat of the weave is drawn four times larger, reduced, then tiled
    fine, cell = 8, tow * 8
    y, x = np.mgrid[0:cell * 4, 0:cell * 4]
    phase = (x // cell + y // cell) % 4
    upright = phase < 2
    across = np.where(upright, x % cell, y % cell)
    along = np.where(upright, phase * cell + y % cell, (phase - 2) * cell + x % cell)
    round_ = np.sin((across + 0.5) / cell * np.pi) ** 0.8
    arch = np.sin((along + 0.5) / (2 * cell) * np.pi)
    tile = (round_ * (0.2 + 0.8 * arch) * np.where(upright, 0.5, 1.0)).astype(np.float32)
    tile = np.asarray(Image.fromarray(tile).resize((tow * 4, tow * 4), Image.BOX))
    weave = np.tile(tile, (h // tile.shape[0] + 1, w // tile.shape[1] + 1))[:h, :w]

    ax = (np.arange(w, dtype=np.float32) / max(1, w - 200))[None, :]
    down = (np.arange(h, dtype=np.float32) / max(1, h - 400))[:, None]

    def band(centre, size, slope=0.0):
        return np.exp(-(((down - centre - slope * (ax - 0.5)) / size) ** 2))

    # the weave shows most where the room is reflected in the lacquer
    lit = 20 + 34 * band(0.26, 0.20, 0.14) + 22 * band(0.80, 0.13, 0.10)
    sheen = 34 * band(0.23, 0.022, 0.14) + 14 * band(0.27, 0.09, 0.14) + 18 * band(0.83, 0.012, 0.10)
    value = (6 + weave * lit + sheen * shine) * depth
    return _picture(np.stack([value * tint[0], value * tint[1], value * tint[2]], axis=2))


SKINS = {
    "Walnut Studio": dict(
        frame=wood,
        face=lambda w, h: gloss(w, h, (36, 36, 38), (12, 12, 13)),
        ink=(228, 224, 212), faint=(160, 156, 144), lcd=(255, 82, 58), lcd_bg=(34, 6, 4),
        wave=("#e2c44a", "#eed268"), lit=(255, 190, 60)),
    "Brushed Aluminium": dict(
        frame=lambda w, h: brushed(w, h, (146, 149, 154), 34, 0.2),
        face=lambda w, h: brushed(w, h, (190, 193, 198), 22, 0.11),
        ink=(18, 19, 22), faint=(40, 42, 48), lcd=(255, 164, 40), lcd_bg=(30, 16, 2),
        wave=("#5ed696", "#86ecb2"), lit=(255, 140, 20)),
    "Gunmetal Blue": dict(
        frame=lambda w, h: brushed(w, h, (23, 31, 45), 15, 0.28),
        face=lambda w, h: brushed(w, h, (37, 49, 69), 13, 0.15),
        ink=(236, 242, 252), faint=(190, 204, 226), lcd=(120, 214, 255), lcd_bg=(4, 16, 30),
        wave=("#60c2ff", "#9cdeff"), lit=(90, 200, 255)),
    "Metallic Red": dict(
        frame=lambda w, h: red_metal(w, h, 0.62),
        face=red_metal,
        ink=(255, 248, 244), faint=(255, 216, 210), lcd=(255, 228, 206), lcd_bg=(26, 3, 3),
        wave=("#d3d8df", "#f2f4f8"), lit=(255, 206, 70)),
    "Carbon Fibre": dict(
        frame=lambda w, h: carbon(w, h, 0.6, 0.5),
        face=carbon,
        ink=(244, 246, 250), faint=(200, 205, 214), lcd=(226, 240, 255), lcd_bg=(3, 4, 6),
        wave=("#d3d8df", "#f2f4f8"), lit=(255, 66, 48)),
}
DEFAULT_SKIN = next(iter(SKINS))


def hexed(colour):
    return "#%02x%02x%02x" % tuple(colour[:3])


def register_skin(name, frame, face, ink, faint, lcd, lcd_bg, wave, lit):
    """Add a skin of your own. frame and face are functions (w, h) -> RGB picture."""
    SKINS[name] = dict(frame=frame, face=face, ink=ink, faint=faint, lcd=lcd, lcd_bg=lcd_bg, wave=wave, lit=lit)


def picture(w, h, path, fit="Fill", size=1.0, brightness=1.0):
    """A surround or faceplate from an image file. "Fill" scales it to cover the
    screen, times `size`: above 1 zooms in, below 1 makes the detail finer and
    mirrors the picture to cover what is left. "Tile" repeats it at `size` times its own size; "Mirrored tile" flips
    every other copy, which hides the joins of a picture not made for tiling."""
    with Image.open(path) as opened:
        art = ImageOps.exif_transpose(opened).convert("RGBA")
    art = Image.alpha_composite(Image.new("RGBA", art.size, (0, 0, 0, 255)), art).convert("RGB")
    if fit == "Fill":
        # like red_metal, the textures are 200 x 400 larger than the screen
        seen = (max(1, w - 200), max(1, h - 400))
        if size > 1.0:              # zoom into the middle
            whole = ImageOps.fit(art, seen, Image.LANCZOS) if art.width * art.height < seen[0] * seen[1] else art
            ratio = seen[0] / seen[1]
            wide = min(whole.width, whole.height * ratio) / size
            left, top = (whole.width - wide) / 2, (whole.height - wide / ratio) / 2
            a = np.asarray(whole.resize(seen, Image.LANCZOS, box=(left, top, left + wide, top + wide / ratio)))
        else:
            small = (max(8, int(seen[0] * size)), max(8, int(seen[1] * size)))
            a = np.asarray(ImageOps.fit(art, small, Image.LANCZOS))
        a = a[:h, :w]
        a = np.pad(a, ((0, h - a.shape[0]), (0, w - a.shape[1]), (0, 0)), mode="symmetric")
    else:
        if size != 1.0:
            art = art.resize((max(8, int(art.width * size)), max(8, int(art.height * size))), Image.LANCZOS)
        a = np.asarray(art)[:h, :w]
        if fit == "Mirrored tile":
            a = np.concatenate([a, a[:, ::-1]], axis=1)
            a = np.concatenate([a, a[::-1]], axis=0)
        a = np.tile(a, (h // a.shape[0] + 1, w // a.shape[1] + 1, 1))[:h, :w]
    return _picture(a.astype(np.float32) * brightness)


# ------------------------------------------------------------------ skins as data
# A recipe says how to make a surround or faceplate, so a skin can be saved as JSON.
# Every material takes hue, tint (colour strength) and saturation. At 0, 0 and 1 they change
# nothing, so skins saved without them look as they always did.
MATERIALS = {
    "Wood": dict(dark=[44, 21, 10], light=[138, 78, 38], brightness=1.0, hue=0, tint=0.0, saturation=1.0),
    "Brushed metal": dict(colour=[146, 149, 154], grain=34, sheen=0.2, hue=0, tint=0.0, saturation=1.0),
    "Polished metal": dict(colour=[255, 3, 3], brightness=1.0, hue=0, tint=0.0, saturation=1.0),
    "Carbon fibre": dict(colour=[240, 242, 255], brightness=1.0, shine=1.0, hue=0, tint=0.0, saturation=1.0),
    "Gloss": dict(top=[36, 36, 38], bottom=[12, 12, 13], speckle=7, hue=0, tint=0.0, saturation=1.0),
    "Picture": dict(file="", fit="Fill", size=1.0, brightness=1.0, hue=0, tint=0.0, saturation=1.0),
}
PICTURE_FITS = ("Fill", "Tile", "Mirrored tile")
PICTURES = "pictures"           # where a skins folder keeps its images
COLOUR_KEYS = ("ink", "faint", "lcd", "lcd_bg", "lit")


def recipe(kind, **changes):
    """A material with its usual settings, changed as given."""
    out = {key: list(v) if isinstance(v, list) else v for key, v in MATERIALS[kind].items()}
    out.update(changes)
    return dict(out, type=kind)


RECIPES = {             # the built-in skins as recipes: (surround, faceplate)
    "Walnut Studio": (recipe("Wood"), recipe("Gloss")),
    "Brushed Aluminium": (recipe("Brushed metal"),
                          recipe("Brushed metal", colour=[190, 193, 198], grain=22, sheen=0.11)),
    "Gunmetal Blue": (recipe("Brushed metal", colour=[23, 31, 45], grain=15, sheen=0.28),
                      recipe("Brushed metal", colour=[37, 49, 69], grain=13, sheen=0.15)),
    "Metallic Red": (recipe("Polished metal", brightness=0.62), recipe("Polished metal")),
    "Carbon Fibre": (recipe("Carbon fibre", brightness=0.6, shine=0.5), recipe("Carbon fibre")),
}


def recolour(image, spec):
    """Hue, colour strength and saturation for a finished texture. The colouring keeps each
    spot's light and shade, so it works on greys and on coloured surfaces alike."""
    if spec["tint"]:
        a = np.array(image.convert("RGB"), np.float32)
        grey = a.max(axis=2)        # the brightest channel: a red turned blue stays as bright
        colour = np.array(colorsys.hsv_to_rgb(spec["hue"] / 360.0, 1.0, 1.0), np.float32)
        a += spec["tint"] * (grey[..., None] * colour - a)
        image = _picture(a)
    return saturate(image, spec["saturation"])


def picture_path(spec, folder):
    """A saved recipe names a file in the skins folder's pictures; the Studio also
    uses a full path for one that has not been saved yet."""
    file = spec["file"]
    return file if os.path.isabs(file) else os.path.join(folder or "", PICTURES, file)


def material(spec, folder=None):
    """The (w, h) -> picture function for a recipe. The same grain every time."""
    spec = recipe(spec["type"], **{k: v for k, v in spec.items() if k != "type"})

    def surface(w, h):
        global _rng
        keep, _rng = _rng, np.random.default_rng(7)
        try:
            kind = spec["type"]
            if kind == "Picture":
                return picture(w, h, picture_path(spec, folder), spec["fit"], spec["size"], spec["brightness"])
            if kind == "Wood":
                return wood(w, h, spec["dark"], spec["light"], spec["brightness"])
            if kind == "Brushed metal":
                return saturate(brushed(w, h, spec["colour"], spec["grain"], spec["sheen"], spec["hue"], spec["tint"]),
                                spec["saturation"])
            if kind == "Polished metal":
                return red_metal(w, h, spec["brightness"], spec["colour"])
            if kind == "Carbon fibre":
                top = max(1, max(spec["colour"]))
                return carbon(w, h, spec["brightness"], spec["shine"], [1.06 * c / top for c in spec["colour"]])
            return gloss(w, h, spec["top"], spec["bottom"], spec["speckle"])
        finally:
            _rng = keep

    def make(w, h):
        image = surface(w, h)
        # brushed metal colours itself, its own way, inside surface()
        return image if spec["type"] == "Brushed metal" else recolour(image, spec)

    return make


def skin_from_data(data, folder=None):
    """A SKINS entry from the contents of a saved skin file."""
    skin = {key: tuple(data[key]) for key in COLOUR_KEYS}
    skin["bold"] = bool(data.get("bold", False))
    if "shadow" in data:        # shadow strength under lettering, 0 (none) to 2; 1 is the usual
        skin["shadow"] = max(0.0, min(2.0, float(data["shadow"])))
    for spec in (data["frame"], data["face"]):
        if spec["type"] == "Picture" and not os.path.isfile(picture_path(spec, folder)):
            raise ValueError("the picture is missing: " + str(spec.get("file")))
    skin.update(wave=tuple(data["wave"]), frame=material(data["frame"], folder),
                face=material(data["face"], folder))
    return skin


SKIN_PREFIX = "[SDS-SKIN] "      # marks a skin file as Skin Design Studio's


def skin_file(name):
    """The file a skin of this name is saved in."""
    return f"{SKIN_PREFIX}{name}.json"


def prefix_skin_files(folder):
    """Give the prefix to skins saved without it. Where both exist, the newer stays."""
    if not os.path.isdir(folder):
        return
    for file in os.listdir(folder):
        if not file.lower().endswith(".json") or file.startswith(SKIN_PREFIX):
            continue
        old = os.path.join(folder, file)
        try:
            with open(old, encoding="utf-8") as handle:
                data = json.load(handle)
            if not (data["frame"] and data["face"] and data["name"]):
                continue
            new = os.path.join(folder, SKIN_PREFIX + file)
            if not os.path.exists(new) or os.path.getmtime(old) > os.path.getmtime(new):
                os.replace(old, new)
        except (OSError, ValueError, KeyError, TypeError):
            continue                    # not a skin, or in use: leave it alone


def load_skins(folder):
    """Add every skin saved in `folder` by Skin Design Studio. Returns their names.
    Call it before add_skin_menu. Files that cannot be read are passed over."""
    names = []
    if not os.path.isdir(folder):
        return names
    for file in sorted(os.listdir(folder)):
        if not file.lower().endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, file), encoding="utf-8") as handle:
                data = json.load(handle)
            name = data["name"]
            if name in RECIPES or name.startswith("_"):
                continue
            SKINS[name] = skin_from_data(data, folder)
            names.append(name)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return names


def tokens(name):
    """A skin's colours as hex strings, for widgets and other toolkits."""
    skin = SKINS[name]
    out = {key: hexed(skin[key]) for key in ("ink", "faint", "lcd", "lcd_bg", "lit")}
    out["wave"] = list(skin["wave"])
    out["screen"] = SCREEN
    out["bold"] = bool(skin.get("bold", False))
    out["shadow"] = skin.get("shadow", 1.0)
    return out


def export(folder, size=(2000, 1500)):
    os.makedirs(folder, exist_ok=True)
    listing = {}
    for name in SKINS:
        if name.startswith("_"):
            continue
        listing[name] = tokens(name)
        for kind in ("frame", "face"):
            file = f"{name.lower().replace(' ', '-')}-{kind}.png"
            SKINS[name][kind](*size).convert("RGB").save(os.path.join(folder, file))
            listing[name][kind] = file
    with open(os.path.join(folder, "skins.json"), "w", encoding="utf-8") as handle:
        json.dump({"default": DEFAULT_SKIN, "skins": listing}, handle, indent=2)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "export":
        export(sys.argv[2])
    else:
        sys.exit(__doc__)
