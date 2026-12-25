"""
JJ Skin Engine: the one way an app gets its look.

    import jj_skin_engine as skin_engine
    rack = skin_engine.load(window, r"...\\[SDS-SKIN] name.json", scale)     # build the panels on `rack`
    skin_engine.apply(rack, other_file)                                      # change the look, at once

The objects (sliders, knobs, buttons, jog wheels, meters, materials, textures) are folders in
library\\. Anything a skin file asks for that isn't there falls back to the default, and is
listed in rack.missing.

A skin that can't be shown at all (no library, a damaged file) raises SkinError, whose words are
meant for the person using the app: catch it, show them, and carry on with the app's own look.
library_problem() says whether the library is usable; PROBLEMS lists objects that failed.

    py jj_skin_engine.py list
    py jj_skin_engine.py copy "C:\\path\\MY APP"      (give an app its own copy, for bundling)
"""
import datetime
import functools
import json
import os
import shutil
import sys

from PIL import Image

SHARED = r"C:\ADRIAN SOFTWARE\_JJ SKIN ENGINE"
FROZEN = getattr(sys, "frozen", False)
ENGINE = (os.path.join(sys._MEIPASS, "skin engine", "engine") if FROZEN
          else os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(ENGINE)
if ENGINE not in sys.path:
    sys.path.insert(0, ENGINE)

import jj_rack_skins as core            # noqa: E402
import jj_rack_skins_ctk as ctk_engine  # noqa: E402

ctk_engine.ART = os.path.join(ENGINE, "art")
ctk_engine.PHOTO = os.path.join(ctk_engine.ART, "jog-wheel.png")

ESSENTIAL = ("sliders", "knobs", "buttons", "jog wheels")   # a panel can't be built without one of each


class SkinError(ValueError):
    """The skin can't be shown. The words are for the person using the app."""


def _has_objects(library):
    def any_of(kind):
        where = os.path.join(library, kind)
        return os.path.isdir(where) and any(os.path.isfile(os.path.join(where, name, "object.json"))
                                            for name in os.listdir(where))
    return all(any_of(kind) for kind in ESSENTIAL)


# On Adrian's PC the shared library is read, so a new object is there at once; a bundled app,
# one on another PC, or one that finds the shared library incomplete reads the copy it carries.
_shared = os.path.join(SHARED, "library")
_own = os.path.join(ROOT, "library")
LIBRARY = _shared if not FROZEN and (_has_objects(_shared) or not os.path.isdir(_own)) else _own

TABLES = {"sliders": ctk_engine.SLIDERS, "knobs": ctk_engine.KNOBS, "buttons": ctk_engine.BUTTONS}
FAMILIES = dict(core.MATERIALS)         # the materials the engine knows how to make
MATERIALS = {}                          # library name -> (family, settings, draw or None)
TEXTURES = {}                           # library name -> picture file
PROBLEMS = []                           # library objects that could not be read


def _code(folder):
    """What draw.py defines. It sees everything in the engine."""
    path = os.path.join(folder, "draw.py")
    if not os.path.isfile(path):
        return {}
    space = dict(vars(ctk_engine))
    space.pop("draw", None)
    space.pop("texture", None)
    with open(path, encoding="utf-8") as handle:
        exec(compile(handle.read(), path, "exec"), space)
    return space


def _problem(line):
    if line not in PROBLEMS:
        PROBLEMS.append(line)


def _guarded(table, default, label, draw):
    """A library drawing that fails while it draws gives way to the usual one, and is noted."""
    @functools.wraps(draw)          # keeps what draw.py set on it, such as .scale
    def safe(*args):
        try:
            return draw(*args)
        except Exception as error:
            _problem(f"{label}: {error!r}")
            spare = table.get(default)
            if spare is None or spare is safe:
                raise SkinError(f"The skin library's {label} is damaged.") from error
            return spare(*args)
    return safe


def library_problem():
    """"" when the library can be used, else what is wrong with it, in plain words."""
    if not os.path.isdir(LIBRARY):
        return f"The skin library folder is missing:\n{LIBRARY}"
    empty = [kind for kind, table in (*TABLES.items(), ("jog wheels", ctk_engine.JOG_WHEELS)) if not table]
    if empty:
        return f"The skin library has no usable {', '.join(empty)}:\n{LIBRARY}"
    return ""


def _objects(kind):
    where, found = os.path.join(LIBRARY, kind), []
    try:
        names = os.listdir(where) if os.path.isdir(where) else ()
    except OSError as error:
        PROBLEMS.append(f"{kind}: {error}")
        names = ()
    for name in names:
        folder = os.path.join(where, name)
        try:
            with open(os.path.join(folder, "object.json"), encoding="utf-8") as handle:
                info = json.load(handle)
            found.append((info.get("order", 1000), info.get("added", ""), name, folder, info))
        except (OSError, ValueError, AttributeError) as error:
            PROBLEMS.append(f"{kind}\\{name}: {error}")
    return [item[2:] for item in sorted(found, key=lambda item: item[:3])]


def _wheel_guard(name, draw):
    def safe(control):
        try:
            return draw(control)
        except Exception as error:
            _problem(f"jog wheels\\{name}: {error!r}")
            return Image.new("RGB", control._size, (44, 46, 52))     # a plain plate where the wheel was
    return safe


def read_library():
    PROBLEMS.clear()
    defaults = {"sliders": ctk_engine.DEFAULT_SLIDER, "knobs": ctk_engine.DEFAULT_KNOB,
                "buttons": ctk_engine.DEFAULT_BUTTON}
    for kind, table in TABLES.items():
        for name, folder, info in _objects(kind):
            try:
                picture = info.get("picture")
                if picture:
                    register = (ctk_engine.register_knob_picture if kind == "knobs"
                                else ctk_engine.register_slider_picture)
                    register(name, os.path.join(folder, picture))
                    continue
                draw = _code(folder)["draw"]
                if "scale" in info:
                    draw.scale = info["scale"]
                table[name] = _guarded(table, defaults[kind], f"{kind}\\{name}", draw)
            except Exception as error:
                PROBLEMS.append(f"{kind}\\{name}: {error}")
    wheels = []
    for name, folder, info in _objects("jog wheels"):
        try:
            draw = _code(folder).get("draw")
            if draw:
                ctk_engine.DRAWN_WHEELS[name] = draw       # guarded below, once all are read
            elif info.get("family") != name:
                raise ValueError("a new jog wheel needs a draw.py")
            wheels.append(name)
        except Exception as error:
            PROBLEMS.append(f"jog wheels\\{name}: {error}")
    ctk_engine.JOG_WHEELS = tuple(wheels)
    for name, draw in list(ctk_engine.DRAWN_WHEELS.items()):
        ctk_engine.DRAWN_WHEELS[name] = _wheel_guard(name, draw)
    for name, folder, info in _objects("materials"):
        try:
            draw = _code(folder).get("texture")
            family = info.get("family", name)
            if not draw and family not in FAMILIES:
                raise ValueError("no such family and no draw.py")
            MATERIALS[name] = (family, info.get("settings", {}), draw)
            core.MATERIALS[name] = dict(FAMILIES.get(family, {}), **info.get("settings", {}))
        except Exception as error:
            PROBLEMS.append(f"materials\\{name}: {error}")
    for name, folder, info in _objects("textures"):
        TEXTURES[name] = os.path.join(folder, info.get("picture", ""))


def family(kind):
    """The engine family a material belongs to (itself, for the built-in ones)."""
    return MATERIALS.get(kind, (kind,))[0]


def add_picture_object(kind, name, source):
    """Put a picture into the library as a new "textures", "sliders" or "knobs" object, and
    return the picture's path. A name already taken gets a number: nothing is ever replaced."""
    taken = {"textures": TEXTURES, "sliders": ctk_engine.SLIDERS, "knobs": ctk_engine.KNOBS}[kind]
    stem, n = name, 2
    while name in taken or os.path.exists(os.path.join(LIBRARY, kind, name)):
        name, n = f"{stem} {n}", n + 1
    folder = os.path.join(LIBRARY, kind, name)
    os.makedirs(folder)
    file = name + os.path.splitext(source)[1].lower()
    target = os.path.join(folder, file)
    shutil.copyfile(source, target)
    with open(os.path.join(folder, "object.json"), "w", encoding="utf-8") as handle:
        json.dump(dict(name=name, kind=kind, added=datetime.date.today().isoformat(), order=1000,
                       picture=file), handle, indent=2)
    if kind == "textures":
        TEXTURES[name] = target
    else:
        (ctk_engine.register_knob_picture if kind == "knobs"
         else ctk_engine.register_slider_picture)(name, target)
    return name, target


_make = core.material


def _material(spec, folder=None):
    """The engine's materials, plus the library's own."""
    family, settings, draw = MATERIALS.get(spec["type"], (spec["type"], {}, None))
    full = dict(settings, **{k: v for k, v in spec.items() if k != "type"})
    if draw:
        def safe(w, h):
            try:
                return draw(w, h, full)
            except Exception as error:
                _problem(f"materials\\{spec['type']}: {error!r}")
                return _make(core.RECIPES["Gunmetal Blue"][0], folder)(w, h)
        return safe
    return _make(dict(full, type=family), folder)


core.material = _material


def _picture_there(spec, folder):
    return os.path.isfile(core.picture_path(spec, folder))


def read_skin(path):
    """A skin file as (name, skin, controls, missing). Raises SkinError."""
    problem = library_problem()
    if problem:
        raise SkinError(problem)
    if not path or not os.path.isfile(path):
        raise SkinError(f"The skin file is not there:\n{path or '(none chosen)'}")
    try:
        return _read_skin(path)
    except SkinError:
        raise
    except Exception as error:
        raise SkinError(f"{os.path.basename(path)} is damaged, or is not a skin file.\n({error})") from error


def _read_skin(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    folder, missing = os.path.dirname(os.path.abspath(path)), []
    name = data.get("name") or os.path.splitext(os.path.basename(path))[0]
    usual = core.SKINS["Gunmetal Blue"]
    for key in core.COLOUR_KEYS + ("wave",):        # a setting the file lacks gets the usual one
        data.setdefault(key, list(usual[key]))
    for part, spare in zip(("frame", "face"), core.RECIPES["Gunmetal Blue"]):
        spec = data.get(part) or {}
        kind = spec.get("type")
        if kind not in MATERIALS and kind not in FAMILIES:
            missing.append(f"material '{kind}' (using Brushed metal)")
            data[part] = spare
        elif kind == "Picture" and not _picture_there(spec, folder):
            stem = os.path.splitext(spec.get("file", ""))[0].rsplit("-", 1)[0]
            if stem in TEXTURES:
                data[part] = dict(spec, file=TEXTURES[stem])
            else:
                missing.append(f"picture '{spec.get('file')}' (using Brushed metal)")
                data[part] = spare
    skin = core.skin_from_data(data, folder)
    ctk_engine.load_parts(folder)           # slider caps and knobs imported beside the file
    asked = data.get("controls", {})
    controls = {}
    for key, table, default in (("slider", ctk_engine.SLIDERS, ctk_engine.DEFAULT_SLIDER),
                                ("knob", ctk_engine.KNOBS, ctk_engine.DEFAULT_KNOB),
                                ("button", ctk_engine.BUTTONS, ctk_engine.DEFAULT_BUTTON),
                                ("wheel", ctk_engine.JOG_WHEELS, ctk_engine.DEFAULT_JOG)):
        want = asked.get(key)
        spare = default if default in table else next(iter(table))      # never name one that isn't there
        if want and want not in table:
            missing.append(f"{key} '{want}' (using {spare})")
        controls[key] = want if want in table else spare
    meters = asked.get("meters", list(ctk_engine.METERS))
    missing += [f"meter '{m}' (not shown)" for m in meters if m not in ctk_engine.METERS]
    controls["meters"] = tuple(m for m in meters if m in ctk_engine.METERS)
    return name, skin, controls, missing


def load(window, path, scale):
    """A Rack dressed as the skin file says. rack.missing lists anything replaced."""
    name, skin, c, missing = read_skin(path)
    core.SKINS[name] = skin
    rack = ctk_engine.Rack(window, name, scale, c["slider"], c["knob"], c["wheel"], c["button"])
    rack.meters, rack.missing = c["meters"], missing
    return rack


def apply(rack, path):
    """Change an open app to another skin file, at once. Returns what was missing.
    (Which meters are shown is settled when the panels are built.)"""
    name, skin, c, missing = read_skin(path)
    core.SKINS[name] = skin
    rack.name = name
    rack._textures.clear()
    rack._fonts.clear()
    rack.refresh()
    for setter, key in ((rack.set_slider, "slider"), (rack.set_knob, "knob"),
                        (rack.set_button, "button"), (rack.set_jog, "wheel")):
        setter(c[key])
    rack.missing = missing
    return missing


def copy_into(app_folder):
    """Give an app its own copy of the engine and library, as they are today."""
    if not _has_objects(os.path.join(SHARED, "library")):
        raise SkinError(f"The shared skin library is missing or incomplete:\n{SHARED}")
    target = os.path.join(app_folder, "skin engine")
    for part in ("engine", "library"):
        shutil.copytree(os.path.join(SHARED, part), os.path.join(target, part), dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
    return target


read_library()

if __name__ == "__main__":
    command = sys.argv[1:2]
    if command == ["list"]:
        for kind, names in (("sliders", ctk_engine.SLIDERS), ("knobs", ctk_engine.KNOBS),
                            ("buttons", ctk_engine.BUTTONS), ("jog wheels", ctk_engine.JOG_WHEELS),
                            ("meters", ctk_engine.METERS), ("materials", MATERIALS), ("textures", TEXTURES)):
            print(f"{kind}: {', '.join(names)}")
        print("problems:", PROBLEMS or "none")
    elif command == ["copy"] and len(sys.argv) == 3 and os.path.isdir(sys.argv[2]):
        print("copied to", copy_into(sys.argv[2]))
    else:
        print(__doc__)
