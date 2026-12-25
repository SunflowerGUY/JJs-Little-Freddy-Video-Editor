# Library object "Black Pointer" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((30, 30, 33), still.r <= 1.0, still.dome(0.55))
    still.fill((16, 16, 18), still.r <= 0.72)
    still.fill((52, 52, 56), still.r <= 0.57, still.turned(0.45))
    teeth = (turning.r > 0.57) & (turning.r <= 0.67)
    turning.fill((70, 70, 76), teeth & (np.sin(turning.a * 48) > 0.2))
    turning.line(0, 0.62, 0.95, 0.085, (226, 40, 34, 255))
    return still.done(), turning.done()
