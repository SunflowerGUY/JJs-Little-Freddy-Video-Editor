# Library object "White Dial" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((168, 166, 158), still.r <= 1.0, still.dome(0.4))
    still.fill((236, 233, 224), still.r <= 0.84, still.dome(0.2))
    teeth = (turning.r <= 0.99) & (turning.r > 0.86)
    turning.fill((110, 108, 102), teeth & (np.sin(turning.a * 34) > 0.55), turning.dome(0.3))
    turning.line(0, 0.28, 0.80, 0.10, (22, 22, 24, 255))
    return still.done(), turning.done()
