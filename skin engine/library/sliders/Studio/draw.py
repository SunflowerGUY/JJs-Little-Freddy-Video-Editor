# Library object "Studio" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    skin = self.rack.skin
    off = self.state != "normal"
    self._block(image, k, (0, 0, w, 34), 4, (14, 14, 16), (44, 44, 47), False, False)
    d = ImageDraw.Draw(image)
    x0, x1, y = 16, w - 16, 17
    for i in range(41):
        x = x0 + (x1 - x0) * i / 40
        long = i % 10 == 0
        tall = 7 if long else (5 if i % 5 == 0 else 3)
        for side in (-1, 1):
            d.line(self._at(k, x, y + side * 6, x, y + side * (6 + tall)),
                   fill=(214, 208, 190) if long else (132, 128, 118), width=max(1, int(k)))
    d.rounded_rectangle(self._at(k, x0 - 4, y - 3, x1 + 4, y + 3), 3 * k, fill=(0, 0, 0))
    d.line(self._at(k, x0, y + 3, x1, y + 3), fill=(118, 118, 122), width=max(1, int(k)))
    for i, mark in enumerate(self.marks):
        x = x0 + (x1 - x0) * i / max(1, len(self.marks) - 1)
        self._words(d, k, x, 42, mark, 9, skin["faint"], "mm")
    cx = x0 + (x1 - x0) * share
    left, top, right, bottom = (int(round(v)) for v in self._at(k, cx - 13, y - 16, cx + 13, y + 16))
    layer = Image.new("L", image.size, 0)
    ImageDraw.Draw(layer).rounded_rectangle((left, top + int(5 * k), right, bottom + int(5 * k)), 3 * k,
                                            fill=200)
    dark = Image.new("RGBA", image.size, (0, 0, 0, 0))
    dark.putalpha(layer.filter(ImageFilter.GaussianBlur(3 * k)))
    image.alpha_composite(dark)
    cw, ch = right - left, bottom - top
    column = np.interp(np.linspace(0, len(self.ribs) - 1, cw), np.arange(len(self.ribs)), self.ribs)
    v = column[None, :] * np.linspace(1.08, 0.82, ch)[:, None] * (0.55 if off else 1.0)
    cap = _picture(np.stack([v, v * 0.985, v * 0.95], axis=2)).convert("RGBA")
    _edge(cap, (0, 0, cw, ch), int(3 * k), True, max(1, int(1.5 * k)))
    cap.putalpha(_mask(cw, ch, int(3 * k)))
    image.alpha_composite(cap, (left, top))
    ImageDraw.Draw(image).line(self._at(k, cx, y - 14, cx, y + 14),
                               fill=(120, 110, 104) if off else (190, 30, 24), width=int(2 * k))
