# Library object "Gold Knob" (sliders). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(self, image, d, k, w, h, share):
    off = self.state != "normal"
    x0, x1, y = 16, w - 16, 17
    cx = x0 + (x1 - x0) * share
    d.rounded_rectangle(self._at(k, x0 - 6, y - 5, x1 + 6, y + 5), 5 * k, fill=(6, 6, 7),
                        outline=(120, 122, 128), width=max(1, int(k)))
    if share > 0 and not off:
        d.rounded_rectangle(self._at(k, x0 - 2, y - 2, max(x0, cx) + 2, y + 2), 2 * k, fill=self.rack.skin["lit"])
    _marks(self, d, k, w)
    r = 15
    _shadow(image, k, _box(self, k, cx - r, y - r, cx + r, y + r), r * k, 5)
    size = int(round(2 * r * k))
    yy, xx = (np.mgrid[0:size, 0:size] - (size - 1) / 2) / (size / 2)
    radius, angle = np.hypot(xx, yy), np.arctan2(yy, xx)
    # turned metal: highlights fanning from the centre, inside a bevelled rim
    face = 168 + 62 * np.cos(2 * (angle + 0.8)) + 20 * np.cos(4 * angle) + 7 * np.sin(radius * 70)
    rim = 150 - 90 * (xx + yy) / 1.42
    v = np.where(radius > 0.76, rim, face) * (0.55 if off else 1.0)
    # gold: warm in the shadows, pale in the highlights
    shades = [np.interp(v, (0, 70, 150, 210, 255), stops) for stops in
              ((20, 112, 208, 250, 255), (12, 74, 160, 214, 248), (4, 18, 52, 112, 196))]
    if off:
        shades = [v, v, v]
    knob = _picture(np.stack(shades, axis=2)).convert("RGBA")
    knob.putalpha(_mask(size, size, size // 2))
    image.alpha_composite(knob, _box(self, k, cx - r, y - r))
    ImageDraw.Draw(image).ellipse(self._at(k, cx - 3, y - 12, cx + 3, y - 6),
                                  fill=(110, 110, 114) if off else self.rack.skin["lit"], outline=(20, 20, 22))
