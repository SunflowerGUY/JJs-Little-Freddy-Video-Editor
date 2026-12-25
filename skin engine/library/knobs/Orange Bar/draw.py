# Library object "Orange Bar" (knobs). It sees everything in the engine (jj_rack_skins_ctk).
# Never rename it or change its look: add a new object instead.


def draw(size, lit):
    still, turning = _Art(size), _Art(size)
    still.fill((214, 78, 36), still.r <= 1.0, still.dome(0.22))
    still.fill((226, 88, 42), still.r <= 0.93, still.dome(0.14))
    bar = (np.abs(turning.x) <= 0.25) & (turning.r <= 0.96)
    across = np.clip(np.abs(turning.x) / 0.25, 0, 1)
    turning.fill((240, 108, 56), bar, 1.22 - 0.5 * across ** 2 - 0.12 * (turning.x > 0))
    turning.dot(0, 0.74, 0.08, (255, 240, 220, 255))
    return still.done(), turning.done()
