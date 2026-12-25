# Library object "Top Hat" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    red = (206, 22, 34)
    still, turning = _Art(size), _Art(size)
    still.fill(red, still.r <= 1.0, still.dome(0.3))
    turning.fill((0, 0, 0), (turning.r <= 0.66))
    flutes = 0.625 + 0.022 * np.sign(np.sin(turning.a * 36))
    turning.fill(red, turning.r <= flutes, 0.92 + 0.14 * np.sin(turning.a * 36))
    turning.fill(red, turning.r <= 0.52, turning.dome(0.35) * 1.08)
    try:
        font = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts",
                                               "bahnschrift.ttf"), max(6, int(turning.n * 0.105)))
    except OSError:
        font = ImageFont.load_default(turning.n * 0.105)
    for number in range(11):
        # placed so that each comes under the fixed mark at its own setting
        turn = SWEEP / 2 - SWEEP * number / 10
        label = Image.new("RGBA", (turning.n // 4, turning.n // 4), (0, 0, 0, 0))
        middle = label.width / 2
        ImageDraw.Draw(label).text((middle, middle), str(number), font=font, fill=(255, 248, 240), anchor="mm")
        x, y = turning.point(turn, 0.82)
        turning.image.alpha_composite(label.rotate(-turn, resample=Image.BICUBIC),
                                      (int(x - middle), int(y - middle)))
    return still.done(), turning.done()
