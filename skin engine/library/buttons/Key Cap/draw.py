# Library object "Key Cap" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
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
