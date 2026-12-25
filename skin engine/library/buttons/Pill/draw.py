# Library object "Pill" (buttons). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(button, image, k, w, h, tint, off, lit):
    top, low, ink = (*_shaded(tint), (255, 255, 255)) if tint else ((102, 103, 110), (32, 33, 37), (240, 238, 232))
    if off:
        top, low, ink = (78, 79, 83), (48, 49, 52), (138, 139, 144)
    down = button._down
    if down:
        top, low = low, top
    shift = 1 if down else 0
    button._block(image, k, (0, shift, w, h + shift), h / 2, top, low, not down, not down)
    shine = Image.new("RGBA", image.size, (0, 0, 0, 0))       # light caught along the top
    ImageDraw.Draw(shine).rounded_rectangle(button._at(k, h * 0.3, 2 + shift, w - h * 0.3, h * 0.44 + shift),
                                            h * 0.21 * k, fill=(255, 255, 255, 18 if off else 46))
    image.alpha_composite(shine.filter(ImageFilter.GaussianBlur(k)))
    return ink, shift, lit is not None
