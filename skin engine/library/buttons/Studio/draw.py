# Library object "Studio" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
    top, low, ink = (*_shaded(tint), (255, 255, 255)) if tint else ((88, 88, 92), (34, 34, 37), (236, 234, 226))
    if off:
        top, low, ink = (78, 79, 83), (50, 51, 54), (138, 139, 144)
    down = button._down
    if down:
        top, low = low, top
    shift = 1 if down else 0
    button._block(image, k, (0, shift, w, h + shift), 5, top, low, not down, not down)
    return ink, shift, lit is not None
