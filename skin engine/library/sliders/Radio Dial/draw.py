# Library object "Radio Dial" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    off = self.state != "normal"
    self._block(image, k, (0, 0, w, 34), 3, (250, 238, 200), (224, 204, 150), False, False)
    d = ImageDraw.Draw(image)
    x0, x1 = 16, w - 16
    ink = (64, 44, 26)
    d.line(self._at(k, x0, 20, x1, 20), fill=ink, width=max(1, int(k)))
    for i in range(51):
        x = x0 + (x1 - x0) * i / 50
        tall = 11 if i % 10 == 0 else 8 if i % 5 == 0 else 4
        d.line(self._at(k, x, 20 - tall, x, 20), fill=ink, width=max(1, int(k)))
    d.rectangle(self._at(k, x0, 24, x1, 27), fill=(186, 150, 96))
    d.rectangle(self._at(k, x0, 24, x0 + (x1 - x0) * share, 27), fill=(150, 130, 120) if off else (168, 52, 30))
    cx = x0 + (x1 - x0) * share
    red = (128, 112, 106) if off else (206, 30, 20)
    _glow(image, k, "rectangle", self._at(k, cx - 1, 0, cx + 6, 34), (60, 30, 0), 2, 90)
    d = ImageDraw.Draw(image)
    d.rectangle(self._at(k, cx - 1.3, -2, cx + 1.3, 34), fill=red)
    box = _box(self, k, cx - 8, 25, cx + 8, 36)
    _shadow(image, k, box, 4 * k, 3)
    _metal(image, k, box, 4 * k, (250, 214, 140, 96), (1.0, 0.82, 0.45), upright=False)    # brass grip
    _marks(self, ImageDraw.Draw(image), k, w)
