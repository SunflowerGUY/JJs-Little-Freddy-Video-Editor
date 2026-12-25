# Library object "Neon Rim" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
    """A black face with a glowing outline; a chosen one of a set glows brighter."""
    button._block(image, k, (0, 0, w, h), 7, (30, 30, 35), (10, 10, 13))
    colour = tint or tuple(button.rack.skin["lit"])
    strong = bool(tint or lit) or button._down
    if off or (lit is False and not button._down):
        colour = (96, 98, 106)
    edge = tuple(int(v) for v in button._at(k, 2, 2, w - 2, h - 2))
    if not off and lit is not False:
        layer = Image.new("RGBA", image.size, colour + (0,))
        mask = Image.new("L", image.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(edge, 6 * k, outline=255, width=int(4 * k))
        layer.putalpha(mask.filter(ImageFilter.GaussianBlur(2.5 * k)).point(
            lambda v: v if strong else v * 2 // 3))
        image.alpha_composite(layer)
    ImageDraw.Draw(image).rounded_rectangle(edge, 6 * k, outline=colour, width=max(1, int(1.6 * k)))
    ink = (112, 114, 122) if off or lit is False else tuple(c + (255 - c) * 2 // 3 for c in colour)
    return ink, 0, False
