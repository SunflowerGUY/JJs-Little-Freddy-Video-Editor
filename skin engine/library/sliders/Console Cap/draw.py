# Library object "Console Cap" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    off = self.state != "normal"
    x0, x1, y = 16, w - 16, 17
    for i in range(21):
        x = x0 + (x1 - x0) * i / 20
        tall = 7 if i % 5 == 0 else 4
        d.line(self._at(k, x, y - 8 - tall, x, y - 8), fill=tuple(self.rack.skin["faint"]), width=max(1, int(k)))
    d.rounded_rectangle(self._at(k, x0 - 5, y - 2.5, x1 + 5, y + 2.5), 2.5 * k, fill=(0, 0, 0),
                        outline=(110, 112, 118), width=max(1, int(k)))
    _marks(self, d, k, w)
    cx = x0 + (x1 - x0) * share
    box = _box(self, k, cx - 15, y - 13, cx + 15, y + 15)
    _shadow(image, k, box, 4 * k, 6)
    colour = (110, 110, 114) if off else self.rack.skin["lit"]
    # a moulded cap in the lamp colour: two dished flanks and a white centre line
    _metal(image, k, box, 4 * k, (235, 150, 205, 245, 245, 205, 150, 235), tuple(c / 255 for c in colour))
    d = ImageDraw.Draw(image)
    d.rectangle(self._at(k, cx - 1.5, y - 11, cx + 1.5, y + 13), fill=(250, 250, 250))
    for dx in (-9, -6, 6, 9):
        d.line(self._at(k, cx + dx, y - 8, cx + dx, y + 10), fill=(0, 0, 0, 255), width=max(1, int(k)))
