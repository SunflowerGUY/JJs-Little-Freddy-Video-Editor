# Library object "Colour Cap" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((34, 35, 39), still.r <= 1.0, still.dome(0.5))
    still.fill(tuple(lit), still.r <= 0.66, still.dome(0.28))
    flutes = (turning.r <= 0.97) & (turning.r > 0.74)
    turning.fill((66, 68, 74), flutes & (np.sin(turning.a * 26) > 0.35), turning.dome(0.5))
    turning.line(0, 0.04, 0.98, 0.16, (10, 10, 12, 255))
    turning.line(0, 0.08, 0.94, 0.05, (92, 94, 100, 255))
    return still.done(), turning.done()
