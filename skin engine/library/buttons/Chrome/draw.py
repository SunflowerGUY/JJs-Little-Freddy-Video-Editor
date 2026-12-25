# Library object "Chrome" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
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
