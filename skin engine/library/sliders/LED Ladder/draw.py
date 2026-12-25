# Library object "LED Ladder" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    off = self.state != "normal"
    lit = (120, 120, 124) if off else self.rack.skin["lit"]
    self._block(image, k, (0, 0, w, 34), 4, (8, 8, 9), (22, 22, 24), False, False)
    d = ImageDraw.Draw(image)
    x0, x1, y = 16, w - 16, 17
    count = max(10, int((x1 - x0) // 9))
    step = (x1 - x0) / count
    for i in range(count):
        left = x0 + i * step + 1.2
        on = (i + 0.5) / count <= share
        tall = 6 + 5 * i / (count - 1)          # the ladder rises towards the loud end
        box = self._at(k, left, y - tall, left + step - 2.4, y + tall)
        if on:
            _glow(image, k, "rectangle", box, lit, 2.5, 140)
            d = ImageDraw.Draw(image)
        d.rectangle(box, fill=lit if on else tuple(30 + c // 9 for c in lit))
    cx = x0 + (x1 - x0) * share
    box = _box(self, k, cx - 5, y - 16, cx + 5, y + 16)
    _shadow(image, k, box, 2 * k)
    _metal(image, k, box, 2 * k, (110, 230, 250, 170, 90), (0.55,) * 3 if off else (1.0, 1.0, 1.02))
    _marks(self, ImageDraw.Draw(image), k, w)
