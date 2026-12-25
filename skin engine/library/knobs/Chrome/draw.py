# Library object "Chrome" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    """The built-in knob, pointer at 12 o'clock."""
    yy, xx = (np.mgrid[0:size, 0:size] - (size - 1) / 2) / (size / 2)
    radius, angle = np.hypot(xx, yy), np.arctan2(yy, xx)
    face = 168 + 62 * np.cos(2 * (angle + 0.8)) + 20 * np.cos(4 * angle) + 7 * np.sin(radius * 70)
    v = np.where(radius > 0.8, 150 - 90 * (xx + yy) / 1.42, face)
    art = _picture(np.stack([v, v * 1.005, v * 1.03], axis=2)).convert("RGBA")
    art.putalpha(_mask(size, size, size // 2))
    ImageDraw.Draw(art).line((size / 2, size * 0.07, size / 2, size * 0.36), fill=tuple(lit) + (255,),
                             width=max(2, size // 14))
    return art
