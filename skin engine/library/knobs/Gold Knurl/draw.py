# Library object "Gold Knurl" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((232, 220, 172), still.r <= 0.91, still.dome(0.12))
    still.fill((196, 178, 122), still.r <= 0.82, still.turned(0.32))
    edge = 1.0 - 0.035 * (np.sin(turning.a * 30) > 0.45)
    turning.fill((14, 13, 11), (turning.r <= edge) & (turning.r > 0.89))
    turning.line(0, 0.42, 0.72, 0.09, (24, 18, 8, 255))
    return still.done(), turning.done()
