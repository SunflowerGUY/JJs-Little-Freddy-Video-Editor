# Library object "Backlit" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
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
