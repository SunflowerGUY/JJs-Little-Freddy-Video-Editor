# Library object "Neon Tube" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    off = self.state != "normal"
    lit = (120, 120, 124) if off else self.rack.skin["lit"]
    x0, x1, y = 16, w - 16, 17
    cx = x0 + (x1 - x0) * share
    d.rounded_rectangle(self._at(k, x0 - 10, y - 10, x1 + 10, y + 10), 10 * k, fill=(10, 11, 13),
                        outline=(150, 156, 166), width=max(1, int(1.2 * k)))
    if share > 0:
        box = self._at(k, x0 - 6, y - 5, max(x0 + 4, cx), y + 5)
        _glow(image, k, "rectangle", box, lit, 5, 190)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle(box, 5 * k, fill=lit)
        d.line(self._at(k, x0 - 2, y - 1, max(x0, cx - 3), y - 1),
               fill=tuple((c + 510) // 3 for c in lit), width=max(1, int(2 * k)))
    # the shine along the top of the glass
    _glow(image, k, "rectangle", self._at(k, x0 - 4, y - 8, x1 + 4, y - 6), (255, 255, 255), 0.8, 90)
    box = _box(self, k, cx - 7, y - 15, cx + 7, y + 15)
    _shadow(image, k, box, 7 * k)
    _metal(image, k, box, 7 * k, (90, 200, 250, 160, 70), (0.55,) * 3 if off else (0.96, 0.98, 1.0))
    d = ImageDraw.Draw(image)
    d.line(self._at(k, cx, y - 8, cx, y + 8), fill=lit, width=max(1, int(2 * k)))
    _marks(self, d, k, w)
